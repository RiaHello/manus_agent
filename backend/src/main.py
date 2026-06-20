"""
Main application entry point using pycore APIServer.
"""

from pycore.api import APIConfig, APIServer
from pycore.core import Logger, LoggerConfig, LogLevel, get_logger
from src.api.routes.health import router as health_router
from src.api.websocket import router as websocket_router
from src.core.config import settings

# Configure logger using pycore
Logger.configure(
    LoggerConfig(level=LogLevel.INFO, app_name="manus_agent", json_format=False)
)
logger = get_logger()


async def startup():
    """Application startup handler."""
    logger.info("Starting Manus Agent...")


async def shutdown():
    """Application shutdown handler."""
    logger.info("Shutting down Manus Agent...")


# Create APIServer with APIConfig
server = APIServer(
    APIConfig(
        title="Manus Agent",
        version="1.0.0",
        host=settings.host,
        port=settings.port,
        debug=settings.debug,
        cors_origins=settings.cors_origins,
    )
)

# Register lifecycle events
server.on_startup(startup)
server.on_shutdown(shutdown)

# Remove pycore's built-in /health endpoint to use our custom one
# pycore.api.APIServer automatically registers a simple /health endpoint
# We need to remove it before registering our custom endpoint
app = server.app
routes_to_remove = []
for route in app.routes:
    if hasattr(route, "path") and route.path == "/health":
        routes_to_remove.append(route)
for route in routes_to_remove:
    app.routes.remove(route)

# Register our custom routes
server.include_router(health_router)
server.include_router(websocket_router)

logger.info(
    "Manus Agent initialized",
    host=settings.host,
    port=settings.port,
    debug=settings.debug,
)
