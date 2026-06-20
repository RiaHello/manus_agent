"""
Health check endpoint.
"""

from datetime import UTC, datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check():
    """
    Health check endpoint.

    Returns:
        JSONResponse with status, version, and timestamp following api-contracts.md format
    """
    return JSONResponse(
        status_code=200,
        content={
            "code": 200,
            "message": "success",
            "data": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": datetime.now(UTC).isoformat(),
            },
        },
    )
