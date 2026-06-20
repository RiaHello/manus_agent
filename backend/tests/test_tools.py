"""
Tests for tool implementations.

Per developer.md:
- Test with mock data (real API tests skipped by default)
- Real API tests can be enabled with REAL_API_TEST=1
"""

import os

import pytest
from src.tools import (
    cloth_advice,
    search_attractions,
    search_restaurants,
    temperature_search,
    web_search,
)


# Temperature search tests
@pytest.mark.asyncio
async def test_temperature_search_mock():
    """Test temperature_search with mock data (no API key)."""
    result = await temperature_search("北京", days=3)

    assert "location" in result
    assert "forecast" in result
    assert result["location"] == "北京"
    assert isinstance(result["forecast"], list)
    forecast_list: list = result["forecast"]  # type: ignore[assignment]
    assert len(forecast_list) <= 3

    # Check first forecast structure
    if forecast_list:
        forecast = forecast_list[0]
        assert "date" in forecast
        assert "weather" in forecast
        assert "temperature_high" in forecast
        assert "temperature_low" in forecast
        assert "wind" in forecast


@pytest.mark.asyncio
async def test_temperature_search_invalid_days():
    """Test temperature_search with invalid days parameter."""
    with pytest.raises(ValueError, match="Days must be between 1 and 7"):
        await temperature_search("北京", days=0)

    with pytest.raises(ValueError, match="Days must be between 1 and 7"):
        await temperature_search("北京", days=10)


@pytest.mark.skipif(
    not os.getenv("REAL_API_TEST"), reason="Real API test disabled"
)
@pytest.mark.asyncio
async def test_temperature_search_real_api():
    """Test temperature_search with real Amap API (requires AMAP_API_KEY)."""
    result = await temperature_search("北京", days=3)

    assert result["location"] == "北京"
    assert len(result["forecast"]) > 0
    assert result["forecast"][0]["temperature_high"] > 0


# Cloth advice tests
@pytest.mark.asyncio
async def test_cloth_advice_mock():
    """Test cloth_advice with mock data (no API key)."""
    result = await cloth_advice(
        temperature_range={"low": 20, "high": 28}, weather="晴"
    )

    assert "advice" in result
    assert "clothes" in result
    assert isinstance(result["advice"], str)
    assert isinstance(result["clothes"], list)
    assert len(result["clothes"]) > 0


@pytest.mark.asyncio
async def test_cloth_advice_cold_weather():
    """Test cloth_advice for cold weather."""
    result = await cloth_advice(
        temperature_range={"low": 5, "high": 10}, weather="多云"
    )

    assert "保暖" in result["advice"] or "厚外套" in str(result["clothes"])


@pytest.mark.asyncio
async def test_cloth_advice_hot_weather():
    """Test cloth_advice for hot weather."""
    result = await cloth_advice(
        temperature_range={"low": 30, "high": 35}, weather="晴"
    )

    assert "炎热" in result["advice"] or "短袖" in str(result["clothes"])


@pytest.mark.asyncio
async def test_cloth_advice_invalid_temperature_range():
    """Test cloth_advice with invalid temperature range."""
    with pytest.raises(ValueError, match="must contain 'low' and 'high' keys"):
        await cloth_advice(
            temperature_range={"min": 20, "max": 28}, weather="晴"
        )


@pytest.mark.skipif(
    not os.getenv("REAL_API_TEST"), reason="Real API test disabled"
)
@pytest.mark.asyncio
async def test_cloth_advice_real_api():
    """Test cloth_advice with real DeepSeek API (requires DEEPSEEK_API_KEY)."""
    result = await cloth_advice(
        temperature_range={"low": 20, "high": 28}, weather="晴"
    )

    assert len(result["advice"]) > 0
    assert len(result["clothes"]) >= 3


# Restaurant search tests
@pytest.mark.asyncio
async def test_search_restaurants_mock():
    """Test search_restaurants with mock data (no API key)."""
    result = await search_restaurants("北京", limit=5)

    assert "restaurants" in result
    assert isinstance(result["restaurants"], list)
    assert len(result["restaurants"]) <= 5

    # Check first restaurant structure
    if result["restaurants"]:
        restaurant = result["restaurants"][0]
        assert "name" in restaurant
        assert "address" in restaurant
        assert "rating" in restaurant
        assert "cuisine" in restaurant
        assert "price_range" in restaurant


@pytest.mark.asyncio
async def test_search_restaurants_with_keywords():
    """Test search_restaurants with keywords."""
    result = await search_restaurants("北京", keywords="烤鸭", limit=3)

    assert len(result["restaurants"]) <= 3


@pytest.mark.asyncio
async def test_search_restaurants_accepts_keyword_alias():
    """Test search_restaurants accepts LLM-friendly keyword alias."""
    result = await search_restaurants("北京", keyword="烤鸭", limit=3)

    assert "restaurants" in result
    assert isinstance(result["restaurants"], list)
    assert len(result["restaurants"]) <= 3


@pytest.mark.asyncio
async def test_search_restaurants_invalid_limit():
    """Test search_restaurants with invalid limit."""
    with pytest.raises(ValueError, match="Limit must be positive"):
        await search_restaurants("北京", limit=0)

    with pytest.raises(ValueError, match="Limit must be positive"):
        await search_restaurants("北京", limit=-1)


@pytest.mark.skipif(
    not os.getenv("REAL_API_TEST"), reason="Real API test disabled"
)
@pytest.mark.asyncio
async def test_search_restaurants_real_api():
    """Test search_restaurants with real Amap API (requires AMAP_API_KEY)."""
    result = await search_restaurants("北京", limit=3)

    assert len(result["restaurants"]) > 0
    assert result["restaurants"][0]["name"] != ""


# Attraction search tests
@pytest.mark.asyncio
async def test_search_attractions_mock():
    """Test search_attractions with mock data (no API key)."""
    result = await search_attractions("北京", limit=5)

    assert "attractions" in result
    assert isinstance(result["attractions"], list)
    assert len(result["attractions"]) <= 5

    # Check first attraction structure
    if result["attractions"]:
        attraction = result["attractions"][0]
        assert "name" in attraction
        assert "address" in attraction
        assert "rating" in attraction
        assert "type" in attraction
        assert "opening_hours" in attraction
        assert "ticket_price" in attraction


@pytest.mark.asyncio
async def test_search_attractions_accepts_keyword():
    """Test search_attractions accepts keyword generated by Executor LLM."""
    result = await search_attractions("北京", keyword="必去景点", limit=3)

    assert "attractions" in result
    assert isinstance(result["attractions"], list)
    assert len(result["attractions"]) <= 3


@pytest.mark.asyncio
async def test_search_attractions_invalid_limit():
    """Test search_attractions with invalid limit."""
    with pytest.raises(ValueError, match="Limit must be positive"):
        await search_attractions("北京", limit=0)


@pytest.mark.skipif(
    not os.getenv("REAL_API_TEST"), reason="Real API test disabled"
)
@pytest.mark.asyncio
async def test_search_attractions_real_api():
    """Test search_attractions with real Amap API (requires AMAP_API_KEY)."""
    result = await search_attractions("北京", limit=3)

    assert len(result["attractions"]) > 0
    assert result["attractions"][0]["name"] != ""


# Web search tests
@pytest.mark.asyncio
async def test_web_search_mock():
    """Test web_search with mock data (no API key)."""
    result = await web_search("北京旅游", limit=5)

    assert "results" in result
    assert isinstance(result["results"], list)
    assert len(result["results"]) <= 5

    # Check first result structure
    if result["results"]:
        search_result = result["results"][0]
        assert "title" in search_result
        assert "url" in search_result
        assert "snippet" in search_result


@pytest.mark.asyncio
async def test_web_search_accepts_max_results_alias():
    """Test web_search accepts max_results generated by older Executor prompt."""
    result = await web_search("北京旅游", max_results=3)

    assert "results" in result
    assert isinstance(result["results"], list)
    assert len(result["results"]) <= 3


@pytest.mark.asyncio
async def test_web_search_empty_query():
    """Test web_search with empty query."""
    with pytest.raises(ValueError, match="Query cannot be empty"):
        await web_search("")

    with pytest.raises(ValueError, match="Query cannot be empty"):
        await web_search("   ")


@pytest.mark.asyncio
async def test_web_search_invalid_limit():
    """Test web_search with invalid limit."""
    with pytest.raises(ValueError, match="Limit must be positive"):
        await web_search("test", limit=0)


@pytest.mark.skipif(
    not os.getenv("REAL_API_TEST"), reason="Real API test disabled"
)
@pytest.mark.asyncio
async def test_web_search_real_api():
    """Test web_search with real Tavily API (requires TAVILY_API_KEY)."""
    result = await web_search("Python programming", limit=3)

    assert len(result["results"]) > 0
    assert result["results"][0]["title"] != ""
    assert result["results"][0]["url"].startswith("http")
