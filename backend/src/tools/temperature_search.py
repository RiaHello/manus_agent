"""
Temperature search tool using Amap Weather API.

Per backend-plugin.md:
- Must use httpx directly (not SDK)
- Must set trust_env=False
- Tool timeout: 30s
- Mock fallback on API failure
"""

import httpx

from pycore.core import get_logger
from src.core.config import settings

logger = get_logger()

# Mock fallback data
MOCK_WEATHER_DATA = {
    "北京": {
        "location": "北京",
        "forecast": [
            {
                "date": "2026-05-24",
                "weather": "晴",
                "temperature_high": 28,
                "temperature_low": 20,
                "wind": "东南风 3级",
            },
            {
                "date": "2026-05-25",
                "weather": "多云",
                "temperature_high": 26,
                "temperature_low": 19,
                "wind": "东风 2级",
            },
            {
                "date": "2026-05-26",
                "weather": "晴",
                "temperature_high": 29,
                "temperature_low": 21,
                "wind": "南风 2级",
            },
        ],
    },
    "上海": {
        "location": "上海",
        "forecast": [
            {
                "date": "2026-05-24",
                "weather": "阴",
                "temperature_high": 24,
                "temperature_low": 18,
                "wind": "东北风 3级",
            }
        ],
    },
    "成都": {
        "location": "成都",
        "forecast": [
            {
                "date": "2026-05-24",
                "weather": "多云",
                "temperature_high": 27,
                "temperature_low": 20,
                "wind": "无持续风向 2级",
            }
        ],
    },
}


async def temperature_search(location: str, days: int = 3) -> dict[str, object]:
    """
    Query weather forecast for a location.

    Args:
        location: City name (e.g., "北京")
        days: Number of days to query (1-7), default 3

    Returns:
        dict with keys:
        - location: City name
        - forecast: List of daily forecasts (date, weather, temperature_high,
          temperature_low, wind)

    Raises:
        ValueError: If days is out of range
    """
    if not 1 <= days <= 7:
        raise ValueError(f"Days must be between 1 and 7, got {days}")

    # Check if API key is configured
    if not settings.amap_api_key:
        logger.warning(
            "Amap API key not configured, using mock data",
            tool="temperature_search",
            location=location,
        )
        return _get_mock_weather(location, days)

    # Amap Weather API endpoint
    # Docs: https://lbs.amap.com/api/webservice/guide/api/weatherinfo
    url = "https://restapi.amap.com/v3/weather/weatherInfo"

    # extensions=all returns forecast data (vs base for realtime only)
    params = {
        "key": settings.amap_api_key,
        "city": location,
        "extensions": "all",  # Get forecast data
    }

    try:
        logger.info(
            "Calling Amap Weather API",
            tool="temperature_search",
            location=location,
            days=days,
        )

        async with httpx.AsyncClient(trust_env=False, timeout=30.0) as client:
            response = await client.get(url, params=params)

            if response.status_code != 200:
                logger.warning(
                    "Amap API returned non-200 status",
                    tool="temperature_search",
                    status_code=response.status_code,
                    response_text=response.text[:200],
                )
                return _get_mock_weather(location, days)

            data = response.json()

            # Check API response status
            # Amap API returns status='1' on success
            if data.get("status") != "1":
                info_msg = data.get("info", "Unknown error")
                logger.warning(
                    "Amap API error response",
                    tool="temperature_search",
                    api_status=data.get("status"),
                    info=info_msg,
                )
                return _get_mock_weather(location, days)

            # Extract forecast data
            # Response structure: {status, count, info, forecasts: [{...}]}
            forecasts = data.get("forecasts", [])
            if not forecasts:
                logger.warning(
                    "Amap API returned no forecast data",
                    tool="temperature_search",
                    response_keys=list(data.keys()),
                )
                return _get_mock_weather(location, days)

            # Parse forecast data
            city_forecast = forecasts[0]
            casts = city_forecast.get("casts", [])[:days]

            result: dict[str, object] = {
                "location": location,
                "forecast": [
                    {
                        "date": cast.get("date", ""),
                        "weather": cast.get(
                            "dayweather", ""
                        ),  # daytime weather
                        "temperature_high": int(
                            cast.get("daytemp", 0)
                        ),  # daytime temp
                        "temperature_low": int(
                            cast.get("nighttemp", 0)
                        ),  # nighttime temp
                        "wind": f"{cast.get('daywind', '')} {cast.get('daypower', '')}",
                    }
                    for cast in casts
                ],
            }

            logger.info(
                "Amap Weather API call succeeded",
                tool="temperature_search",
                location=location,
                forecast_days=len(result["forecast"]),  # type: ignore[arg-type]
            )
            return result

    except httpx.TimeoutException:
        logger.warning(
            "Amap Weather API call timed out (>30s)",
            tool="temperature_search",
            location=location,
        )
        return _get_mock_weather(location, days)

    except Exception as e:
        logger.warning(
            "Amap Weather API call failed",
            tool="temperature_search",
            location=location,
            error_type=type(e).__name__,
            detail=str(e)[:200],
        )
        return _get_mock_weather(location, days)


def _get_mock_weather(location: str, days: int) -> dict[str, object]:
    """
    Get mock weather data as fallback.

    Args:
        location: City name
        days: Number of days

    Returns:
        Mock weather data structure
    """
    # Return predefined mock data if available
    if location in MOCK_WEATHER_DATA:
        mock = MOCK_WEATHER_DATA[location]
        return {
            "location": mock["location"],
            "forecast": mock["forecast"][:days],
        }

    # Generic fallback
    return {
        "location": location,
        "forecast": [
            {
                "date": "2026-05-24",
                "weather": "晴",
                "temperature_high": 25,
                "temperature_low": 18,
                "wind": "东风 2级",
            }
        ][:days],
    }
