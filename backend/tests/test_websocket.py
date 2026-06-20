"""
WebSocket endpoint tests.

Tests:
- Connection establishment and graceful disconnection
- Heartbeat ping/pong mechanism
- Query message parsing and validation
- Error handling for invalid input
- Connection cleanup on disconnect
"""


import pytest
from fastapi.testclient import TestClient
from src.main import app


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


def test_websocket_connection(client):
    """Test WebSocket connection can be established."""
    with client.websocket_connect("/ws") as websocket:
        # Connection should be accepted
        assert websocket is not None


@pytest.mark.integration
def test_websocket_valid_query(client):
    """Test valid query message is accepted and processed (integration test)."""
    with client.websocket_connect("/ws") as websocket:
        # Send valid query
        query_message = {"type": "query", "payload": {"query": "帮我规划北京3日游"}}
        websocket.send_json(query_message)

        # After T-007, first message is node_status (not log)
        response = websocket.receive_json()
        # Should receive node_status (LangGraph workflow started)
        assert response["type"] in ["node_status", "log"]


def test_websocket_empty_query(client):
    """Test empty query is rejected with INVALID_INPUT error."""
    with client.websocket_connect("/ws") as websocket:
        # Send empty query
        query_message = {"type": "query", "payload": {"query": ""}}
        websocket.send_json(query_message)

        # Should receive error response
        response = websocket.receive_json()
        assert response["type"] == "error"
        assert response["payload"]["error_code"] == "INVALID_INPUT"
        assert "不能为空" in response["payload"]["message"]


def test_websocket_query_too_long(client):
    """Test query exceeding 500 chars is rejected."""
    with client.websocket_connect("/ws") as websocket:
        # Send query with 501 characters
        long_query = "a" * 501
        query_message = {"type": "query", "payload": {"query": long_query}}
        websocket.send_json(query_message)

        # Should receive error response
        response = websocket.receive_json()
        assert response["type"] == "error"
        assert response["payload"]["error_code"] == "INVALID_INPUT"


def test_websocket_invalid_json(client):
    """Test invalid JSON format is rejected."""
    with client.websocket_connect("/ws") as websocket:
        # Send malformed JSON
        websocket.send_text("not a json")

        # Should receive error response
        response = websocket.receive_json()
        assert response["type"] == "error"
        assert response["payload"]["error_code"] == "INVALID_INPUT"
        assert "Invalid JSON" in response["payload"]["message"]


def test_websocket_invalid_message_structure(client):
    """Test message with invalid structure is rejected."""
    with client.websocket_connect("/ws") as websocket:
        # Send message with wrong type
        invalid_message = {"type": "invalid_type", "payload": {"query": "test"}}
        websocket.send_json(invalid_message)

        # Should receive error response
        response = websocket.receive_json()
        assert response["type"] == "error"
        assert response["payload"]["error_code"] == "INVALID_INPUT"
        assert "Validation failed" in response["payload"]["message"]


def test_websocket_heartbeat(client):
    """
    Test heartbeat ping/pong mechanism.
    
    Backend sends 'ping' every 30s, frontend should reply 'pong'.
    This test verifies that 'pong' messages don't break the connection.
    """
    with client.websocket_connect("/ws") as websocket:
        # Simulate client sending pong in response to server ping
        # Note: Actual heartbeat testing requires async test setup
        # This test verifies pong handling doesn't break connection
        websocket.send_text("pong")

        # Send valid query to verify connection still works
        query_message = {"type": "query", "payload": {"query": "test"}}
        websocket.send_json(query_message)

        # Should receive response (note: may be node_status or log depending on workflow state)
        response = websocket.receive_json()
        assert response["type"] in ["log", "node_status", "waiting_for_next"]


def test_websocket_disconnect_cleanup(client):
    """Test connection cleanup on disconnect."""
    with client.websocket_connect("/ws") as websocket:
        # Send a message to establish connection
        query_message = {"type": "query", "payload": {"query": "test"}}
        websocket.send_json(query_message)
        websocket.receive_json()  # Consume response

    # After exiting context, connection should be cleaned up
    # (verified by no errors during teardown)


def test_websocket_multiple_queries(client):
    """Test multiple sequential queries on same connection."""
    with client.websocket_connect("/ws") as websocket:
        queries = ["北京3日游", "上海周末游", "成都美食推荐"]

        for query in queries:
            query_message = {"type": "query", "payload": {"query": query}}
            websocket.send_json(query_message)

            response = websocket.receive_json()
            assert response["type"] == "log"
            assert query in str(response["payload"]["input"])


def test_websocket_query_boundary_lengths(client):
    """Test query at boundary lengths (1 char and 500 chars)."""
    with client.websocket_connect("/ws") as websocket:
        # Test minimum valid length (1 char)
        query_message = {"type": "query", "payload": {"query": "a"}}
        websocket.send_json(query_message)
        response = websocket.receive_json()
        assert response["type"] == "log"

        # Test maximum valid length (500 chars)
        query_message = {"type": "query", "payload": {"query": "b" * 500}}
        websocket.send_json(query_message)
        response = websocket.receive_json()
        assert response["type"] == "log"
