"""
Configuration management using pydantic-settings BaseSettings.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Application settings loaded from .env file"""

    # Server configuration
    host: str = "127.0.0.1"
    port: int = 8099
    debug: bool = False

    # CORS - handle both string and list formats
    cors_origins: list[str] = [
        "http://localhost:5199",
        "http://127.0.0.1:5199",
        "http://localhost:5175",
        "http://127.0.0.1:5175",
    ]

    # External services
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    amap_api_key: str = ""
    tavily_api_key: str = ""

    # Pydantic settings config to load from .env file
    # Determine .env file path - support both running from backend/ and project root
    model_config = SettingsConfigDict(
        env_file=".env" if Path(".env").exists() else "backend/.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


# Initialize settings by directly instantiating AppSettings
# This will automatically load from .env file via pydantic-settings
settings = AppSettings()
