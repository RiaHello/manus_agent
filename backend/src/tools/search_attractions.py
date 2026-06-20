"""
Attraction search tool using Amap POI API.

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
MOCK_ATTRACTIONS = {
    "北京": [
        {
            "name": "故宫博物院",
            "address": "北京市东城区景山前街4号",
            "rating": 4.8,
            "type": "历史文化",
            "opening_hours": "8:30-17:00",
            "ticket_price": "60元",
        },
        {
            "name": "八达岭长城",
            "address": "北京市延庆区八达岭镇",
            "rating": 4.7,
            "type": "历史遗迹",
            "opening_hours": "7:00-18:00",
            "ticket_price": "40元",
        },
        {
            "name": "颐和园",
            "address": "北京市海淀区新建宫门路19号",
            "rating": 4.7,
            "type": "园林景观",
            "opening_hours": "6:30-18:00",
            "ticket_price": "30元",
        },
        {
            "name": "天坛公园",
            "address": "北京市东城区天坛东里甲1号",
            "rating": 4.6,
            "type": "历史文化",
            "opening_hours": "6:00-22:00",
            "ticket_price": "15元",
        },
        {
            "name": "鸟巢（国家体育场）",
            "address": "北京市朝阳区国家体育场南路1号",
            "rating": 4.5,
            "type": "现代建筑",
            "opening_hours": "9:00-21:00",
            "ticket_price": "50元",
        },
    ],
    "上海": [
        {
            "name": "外滩",
            "address": "上海市黄浦区中山东一路",
            "rating": 4.7,
            "type": "城市地标",
            "opening_hours": "全天开放",
            "ticket_price": "免费",
        }
    ],
    "成都": [
        {
            "name": "成都大熊猫繁育研究基地",
            "address": "成都市成华区外北熊猫大道1375号",
            "rating": 4.8,
            "type": "动物园",
            "opening_hours": "7:30-18:00",
            "ticket_price": "55元",
        }
    ],
}


async def search_attractions(
    location: str, keyword: str = "", limit: int = 5
) -> dict[str, object]:
    """
    Search tourist attractions using Amap POI API.

    Args:
        location: City name (e.g., "北京")
        keyword: Search keyword (optional, e.g., "故宫", "必去景点")
        limit: Maximum number of results (default: 5)

    Returns:
        dict with key:
        - attractions: List of attraction objects (name, address, rating, type,
          opening_hours, ticket_price)

    Raises:
        ValueError: If limit is invalid
    """
    if limit <= 0:
        raise ValueError(f"Limit must be positive, got {limit}")

    # Check if API key is configured
    if not settings.amap_api_key:
        logger.warning(
            "Amap API key not configured, using mock data",
            tool="search_attractions",
            location=location,
        )
        return _get_mock_attractions(location, limit)

    # Amap POI Search API endpoint
    url = "https://restapi.amap.com/v3/place/text"

    # Type code 110000 for tourist attractions (风景名胜)
    params: dict[str, str | int] = {
        "key": settings.amap_api_key,
        "keywords": f"{keyword} 景点" if keyword else "景点",
        "city": location,
        "types": "110000",  # Tourist attraction category code
        "offset": min(limit, 20),  # Amap API max offset is 20
        "extensions": "all",  # Get detailed info
    }

    try:
        logger.info(
            "Calling Amap POI API for attractions",
            tool="search_attractions",
            location=location,
            keyword=keyword,
            limit=limit,
        )

        async with httpx.AsyncClient(trust_env=False, timeout=30.0) as client:
            response = await client.get(url, params=params)

            if response.status_code != 200:
                logger.warning(
                    "Amap POI API returned non-200 status",
                    tool="search_attractions",
                    status_code=response.status_code,
                    response_text=response.text[:200],
                )
                return _get_mock_attractions(location, limit)

            data = response.json()

            # Check API response status
            if data.get("status") != "1":
                info_msg = data.get("info", "Unknown error")
                logger.warning(
                    "Amap POI API error response",
                    tool="search_attractions",
                    api_status=data.get("status"),
                    info=info_msg,
                )
                return _get_mock_attractions(location, limit)

            # Extract POI data
            pois = data.get("pois", [])
            if not pois:
                logger.warning(
                    "Amap POI API returned no results",
                    tool="search_attractions",
                    location=location,
                )
                return _get_mock_attractions(location, limit)

            # Parse attraction data
            attractions: list[dict[str, object]] = []
            for poi in pois[:limit]:
                # Extract basic info
                name = poi.get("name", "")
                address = poi.get("address", "")

                # Parse type string for attraction type
                type_str = poi.get("type", "")
                attr_type = "景点" if type_str else "旅游景点"

                # Rating might not be available in basic response
                rating = 4.5

                attractions.append(
                    {
                        "name": name,
                        "address": address,
                        "rating": rating,
                        "type": attr_type,
                        "opening_hours": "9:00-17:00",  # Generic hours
                        "ticket_price": "详情请咨询景区",
                    }
                )

            result: dict[str, object] = {"attractions": attractions}

            logger.info(
                "Amap POI attraction search succeeded",
                tool="search_attractions",
                location=location,
                result_count=len(attractions),
            )
            return result

    except httpx.TimeoutException:
        logger.warning(
            "Amap POI API call timed out (>30s)",
            tool="search_attractions",
            location=location,
        )
        return _get_mock_attractions(location, limit)

    except Exception as e:
        logger.warning(
            "Amap POI API call failed",
            tool="search_attractions",
            location=location,
            error_type=type(e).__name__,
            detail=str(e)[:200],
        )
        return _get_mock_attractions(location, limit)


def _get_mock_attractions(location: str, limit: int) -> dict[str, object]:
    """
    Get mock attraction data as fallback.

    Args:
        location: City name
        limit: Number of results

    Returns:
        Mock attraction data structure
    """
    # Return predefined mock data if available
    if location in MOCK_ATTRACTIONS:
        attractions = MOCK_ATTRACTIONS[location][:limit]
        return {"attractions": attractions}

    # Generic fallback
    return {
        "attractions": [
            {
                "name": f"{location}著名景点",
                "address": f"{location}市中心区",
                "rating": 4.5,
                "type": "旅游景点",
                "opening_hours": "9:00-17:00",
                "ticket_price": "详情请咨询景区",
            }
        ][:limit]
    }
