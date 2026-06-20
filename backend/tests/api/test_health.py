"""
Tests for health check endpoint.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create test client for FastAPI app."""
    from src.main import app

    return TestClient(app)


def test_health_check_success(client):
    """Test health check endpoint returns 200 with correct structure."""
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()
    assert data["code"] == 200
    assert data["message"] == "success"
    assert "data" in data

    health_data = data["data"]
    assert health_data["status"] == "healthy"
    assert health_data["version"] == "1.0.0"
    assert "timestamp" in health_data


def test_health_check_response_format(client):
    """Test health check response matches api-contracts.md format."""
    response = client.get("/health")
    data = response.json()

    # Check unified response format
    assert "code" in data
    assert "message" in data
    assert "data" in data

    # Check health data fields
    health_data = data["data"]
    assert "status" in health_data
    assert "version" in health_data
    assert "timestamp" in health_data

    # Check timestamp is ISO 8601 format
    timestamp = health_data["timestamp"]
    assert "T" in timestamp
    assert "Z" in timestamp or "+" in timestamp or "-" in timestamp
