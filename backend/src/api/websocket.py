"""
WebSocket endpoint for real-time Agent communication.

Implements:
- Connection management with active connections tracking
- 30-second heartbeat ping/pong mechanism
- Query message parsing and validation (1-500 chars)
- Graceful disconnection cleanup
"""

import asyncio
import json
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from pycore.core import get_logger
from src.models.websocket import ClientMessage, ErrorPayload, QueryPayload

logger = get_logger()

router = APIRouter()

# Active WebSocket connections registry
# Key: connection_id (generated UUID), Value: WebSocket instance
active_connections: dict[str, WebSocket] = {}

# Active workflow next_step events for manual control
# Key: connection_id, Value: AsyncIO Event
active_next_step_events: dict[str, Any] = {}

# Heartbeat configuration
HEARTBEAT_INTERVAL = 30  # seconds
HEARTBEAT_TIMEOUT = 90  # 3 missed pings = disconnect


class ConnectionManager:
    """Manages WebSocket connections lifecycle."""

    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}
        self.heartbeat_tasks: dict[str, asyncio.Task] = {}

    async def connect(self, websocket: WebSocket, connection_id: str):
        """Accept new WebSocket connection and start heartbeat."""
        await websocket.accept()
        self.active_connections[connection_id] = websocket
        logger.info("WebSocket connected", connection_id=connection_id)

        # Start heartbeat monitoring
        heartbeat_task = asyncio.create_task(self._heartbeat_loop(connection_id))
        self.heartbeat_tasks[connection_id] = heartbeat_task

    def disconnect(self, connection_id: str):
        """Remove connection and cancel heartbeat task."""
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]
            logger.info("WebSocket disconnected", connection_id=connection_id)

        if connection_id in self.heartbeat_tasks:
            self.heartbeat_tasks[connection_id].cancel()
            del self.heartbeat_tasks[connection_id]

        # Clean up next_step event
        if connection_id in active_next_step_events:
            del active_next_step_events[connection_id]

    async def send_message(
        self, connection_id: str, message_type: str, payload: dict
    ):
        """Send structured message to client."""
        websocket = self.active_connections.get(connection_id)
        if not websocket:
            logger.warning(
                "Attempted to send to non-existent connection",
                connection_id=connection_id,
            )
            return

        try:
            message = {"type": message_type, "payload": payload}
            await websocket.send_json(message)
            logger.debug(
                "Message sent", connection_id=connection_id, message_type=message_type
            )
        except Exception as e:
            logger.error(
                "Failed to send message",
                connection_id=connection_id,
                error_msg=str(e),
            )
            self.disconnect(connection_id)

    async def send_error(
        self,
        connection_id: str,
        error_msg: str,
        error_code: str = "UNKNOWN",
        node: str | None = None,
    ):
        """Send error message to client."""
        payload = ErrorPayload(
            message=error_msg,
            node=node,  # type: ignore
            error_code=error_code,  # type: ignore
            timestamp=datetime.now(UTC).isoformat(),
        )
        await self.send_message(connection_id, "error", payload.model_dump())

    async def _heartbeat_loop(self, connection_id: str):
        """Send periodic ping to client and expect pong response."""
        try:
            while connection_id in self.active_connections:
                await asyncio.sleep(HEARTBEAT_INTERVAL)

                websocket = self.active_connections.get(connection_id)
                if not websocket:
                    break

                try:
                    # Send ping, FastAPI WebSocket handles pong automatically
                    await websocket.send_text("ping")
                    logger.debug("Heartbeat ping sent", connection_id=connection_id)
                except Exception as e:
                    logger.warning(
                        "Heartbeat failed",
                        connection_id=connection_id,
                        error_msg=str(e),
                    )
                    self.disconnect(connection_id)
                    break
        except asyncio.CancelledError:
            logger.debug("Heartbeat task cancelled", connection_id=connection_id)


# Global connection manager instance
manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for Agent communication.

    Message format (Client -> Server):
        {"type": "query", "payload": {"query": "..."}}

    Error format (Server -> Client):
        {"type": "error", "payload": {"message": "...", "error_code": "...", ...}}
    """
    # Generate unique connection ID
    import uuid

    connection_id = str(uuid.uuid4())

    await manager.connect(websocket, connection_id)

    try:
        while True:
            # Receive message from client
            raw_message = await websocket.receive_text()

            # Skip heartbeat pong responses
            if raw_message.lower() == "pong":
                logger.debug("Heartbeat pong received", connection_id=connection_id)
                continue

            # Parse JSON message
            try:
                message_data = json.loads(raw_message)
            except json.JSONDecodeError:
                await manager.send_error(
                    connection_id,
                    "Invalid JSON format",
                    error_code="INVALID_INPUT",
                )
                continue

            # Validate message structure
            try:
                client_message = ClientMessage.model_validate(message_data)
            except ValidationError as e:
                # Check for specific validation errors to provide friendly messages
                errors = e.errors()
                user_friendly_message = None

                for error in errors:
                    # Check if error is about query length
                    if (
                        "payload" in error.get("loc", [])
                        and "query" in error.get("loc", [])
                    ):
                        error_type = error.get("type", "")
                        if "too_short" in error_type or "string_too_short" in error_type:
                            user_friendly_message = "Query 不能为空"
                        elif (
                            "too_long" in error_type or "string_too_long" in error_type
                        ):
                            user_friendly_message = "Query 过长"

                # Use friendly message if available, otherwise use detailed error
                if user_friendly_message:
                    error_msg = user_friendly_message
                else:
                    error_details = "; ".join(
                        [f"{err['loc'][0]}: {err['msg']}" for err in errors]
                    )
                    error_msg = f"Validation failed: {error_details}"

                await manager.send_error(
                    connection_id,
                    error_msg,
                    error_code="INVALID_INPUT",
                )
                logger.warning(
                    "Invalid message format",
                    connection_id=connection_id,
                    error_detail=error_msg,
                )
                continue

            # Process query message
            if client_message.type == "query":
                query_payload = client_message.payload
                if not isinstance(query_payload, QueryPayload):
                    await manager.send_error(
                        connection_id,
                        "Invalid payload for query message",
                        error_code="INVALID_INPUT",
                    )
                    continue

                query_text = query_payload.query
                manual_control = query_payload.manual_control

                # Validate query length (already done by Pydantic Field constraints)
                if not query_text or len(query_text) > 500:
                    await manager.send_error(
                        connection_id,
                        "Query 不能为空" if not query_text else "Query 过长",
                        error_code="INVALID_INPUT",
                    )
                    logger.warning(
                        "Invalid query length",
                        connection_id=connection_id,
                        query_length=len(query_text),
                    )
                    continue

                logger.info(
                    "Query received",
                    connection_id=connection_id,
                    query_length=len(query_text),
                    manual_control=manual_control,
                )

                # T-007: Integrate LangGraph Workflow with WebSocket callback
                try:
                    from src.core.workflow import run_workflow_with_connection

                    # Create callback to push WebSocket messages
                    async def ws_callback(message: dict):
                        """
                        Callback to push workflow updates to client.

                        Message format: {"type": "...", "payload": {...}}
                        """
                        message_type = message.get("type", "")
                        payload = message.get("payload", {})

                        # Add timestamp if not present
                        if "timestamp" not in payload:
                            payload["timestamp"] = datetime.now(UTC).isoformat()

                        await manager.send_message(connection_id, message_type, payload)

                    # If manual_control is enabled, create and store next_step event
                    if manual_control:
                        next_step_event = asyncio.Event()
                        active_next_step_events[connection_id] = next_step_event

                        # Run workflow in background (non-blocking)
                        # Use default arguments to bind loop variables
                        async def run_workflow_task(
                            q=query_text,
                            cb=ws_callback,
                            evt=next_step_event,
                            conn_id=connection_id,
                        ):
                            try:
                                final_state = await run_workflow_with_connection(
                                    q,
                                    callback=cb,
                                    manual_control=True,
                                    next_step_event=evt,
                                )
                                # Check for workflow error
                                if final_state.get("error") and not final_state.get("final_answer"):
                                    logger.warning(
                                        "Workflow ended with error",
                                        connection_id=conn_id,
                                        error_msg=final_state["error"],
                                    )
                            except Exception as e:
                                logger.error(
                                    "Workflow execution failed in background",
                                    connection_id=conn_id,
                                    error_type=type(e).__name__,
                                    detail=str(e),
                                )
                                await manager.send_error(
                                    conn_id,
                                    f"系统错误: {str(e)}",
                                    error_code="UNKNOWN",
                                )
                            finally:
                                # Clean up next_step event after completion
                                if conn_id in active_next_step_events:
                                    del active_next_step_events[conn_id]

                        asyncio.create_task(run_workflow_task())
                    else:
                        # Run workflow normally (blocking)
                        final_state = await run_workflow_with_connection(
                            query_text,
                            callback=ws_callback,
                            manual_control=False,
                            next_step_event=None,
                        )

                        # Check for workflow error (final_answer should be None if error)
                        if final_state.get("error") and not final_state.get("final_answer"):
                            # Error should already be pushed by workflow nodes
                            logger.warning(
                                "Workflow ended with error",
                                connection_id=connection_id,
                                error_msg=final_state["error"],
                            )

                except Exception as e:
                    logger.error(
                        "Workflow execution failed",
                        connection_id=connection_id,
                        error_type=type(e).__name__,
                        detail=str(e),
                    )
                    await manager.send_error(
                        connection_id,
                        f"系统错误: {str(e)}",
                        error_code="UNKNOWN",
                    )

            # Process next_step message (for manual control)
            elif client_message.type == "next_step":
                logger.info("Next step triggered", connection_id=connection_id)

                # Check if there's an active next_step event for this connection
                if connection_id not in active_next_step_events:
                    await manager.send_error(
                        connection_id,
                        "No active workflow with manual control found",
                        error_code="INVALID_INPUT",
                    )
                    continue

                # Signal the workflow to continue
                next_step_event = active_next_step_events[connection_id]
                next_step_event.set()
                logger.info("Next step event signaled", connection_id=connection_id)

    except WebSocketDisconnect:
        logger.info("Client disconnected gracefully", connection_id=connection_id)
    except Exception as e:
        logger.error(
            "WebSocket error", connection_id=connection_id, error_msg=str(e)
        )
    finally:
        manager.disconnect(connection_id)
