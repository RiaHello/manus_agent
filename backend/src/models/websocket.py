"""
WebSocket message models following api-contracts.md.
"""

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

# ===== Client -> Server Messages =====


class QueryPayload(BaseModel):
    """Query payload from client."""

    query: str = Field(..., min_length=1, max_length=500)
    manual_control: bool = Field(default=False)  # Enable manual step control


class NextStepPayload(BaseModel):
    """Next step trigger payload from client."""

    pass  # No additional fields needed


class ClientMessage(BaseModel):
    """Client message wrapper."""

    type: Literal["query", "next_step"]
    payload: QueryPayload | NextStepPayload


# ===== Server -> Client Messages =====


class NodeStatusPayload(BaseModel):
    """Node status update payload."""

    node: Literal["planner", "executor"]
    status: Literal["idle", "running", "completed", "error"]
    iteration: int | None = None
    max_iterations: int | None = None
    subtask_index: int | None = None
    total_subtasks: int | None = None
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class EdgeHighlightPayload(BaseModel):
    """Edge highlight payload."""

    from_: Literal["planner", "executor"] = Field(..., alias="from")
    to: Literal["planner", "executor"]
    direction: Literal["down", "up"]
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())

    class Config:
        populate_by_name = True


class LogPayload(BaseModel):
    """Log entry payload."""

    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    node: Literal["planner", "executor"]
    action: str
    input: str | dict | list
    output: str | dict | list


class FinalAnswerPayload(BaseModel):
    """Final answer payload."""

    answer: str
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ErrorPayload(BaseModel):
    """Error payload."""

    message: str
    node: Literal["planner", "executor"] | None = None
    error_code: Literal[
        "TOOL_TIMEOUT",
        "TOOL_FAILED",
        "LLM_ERROR",
        "MAX_ITERATIONS",
        "INVALID_INPUT",
        "UNKNOWN",
    ]
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class WaitingForNextPayload(BaseModel):
    """Waiting for next step payload."""

    node: Literal["planner", "executor", "synthesizer"]
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())


class ServerMessage(BaseModel):
    """Server message wrapper for all server -> client messages."""

    type: Literal["node_status", "edge_highlight", "log", "final_answer", "error", "waiting_for_next"]
    payload: (
        NodeStatusPayload
        | EdgeHighlightPayload
        | LogPayload
        | FinalAnswerPayload
        | ErrorPayload
        | WaitingForNextPayload
    )
