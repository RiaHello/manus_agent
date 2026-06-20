"""
Restaurant search tool using Amap POI API.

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
MOCK_RESTAURANTS = {
    "北京": [
        {
            "name": "全聚德烤鸭店（前门店）",
            "address": "北京市东城区前门大街30号",
            "rating": 4.5,
            "cuisine": "北京菜",
            "price_range": "150-250元/人",
        },
        {
            "name": "便宜坊烤鸭店（鲜鱼口店）",
            "address": "北京市东城区鲜鱼口街97号",
            "rating": 4.4,
            "cuisine": "北京菜",
            "price_range": "100-180元/人",
        },
        {
            "name": "四季民福烤鸭店（故宫店）",
            "address": "北京市东城区南池子大街11号",
            "rating": 4.6,
            "cuisine": "北京菜",
            "price_range": "120-200元/人",
        },
        {
            "name": "大董烤鸭（工体店）",
            "address": "北京市朝阳区工人体育场南路4号",
            "rating": 4.7,
            "cuisine": "北京菜",
            "price_range": "200-300元/人",
        },
        {
            "name": "海底捞火锅（王府井店）",
            "address": "北京市东城区王府井大街138号",
            "rating": 4.5,
            "cuisine": "火锅",
            "price_range": "80-150元/人",
        },
    ],
    "上海": [
        {
            "name": "南翔馒头店",
            "address": "上海市黄浦区豫园老街85号",
            "rating": 4.3,
            "cuisine": "上海菜",
            "price_range": "50-100元/人",
        }
    ],
    "成都": [
        {
            "name": "小龙坎火锅（春熙路店）",
            "address": "成都市锦江区春熙路123号",
            "rating": 4.5,
            "cuisine": "火锅",
            "price_range": "80-150元/人",
        }
    ],
}


async def search_restaurants(
    location: str, keywords: str = "", limit: int = 5, keyword: str | None = None
) -> dict[str, object]:
    """
    Search restaurants using Amap POI API.

    Args:
        location: City or region name (e.g., "北京")
        keywords: Search keywords (optional, e.g., "烤鸭")
        limit: Maximum number of results (default: 5)
        keyword: Backward-compatible alias for keywords

    Returns:
        dict with key:
        - restaurants: List of restaurant objects (name, address, rating, cuisine, price_range)

    Raises:
        ValueError: If limit is invalid
    """
    if limit <= 0:
        raise ValueError(f"Limit must be positive, got {limit}")

    if keyword and not keywords:
        keywords = keyword

    # Check if API key is configured
    if not settings.amap_api_key:
        logger.warning(
            "Amap API key not configured, using mock data",
            tool="search_restaurants",
            location=location,
        )
        return _get_mock_restaurants(location, limit)

    # Amap POI Search API endpoint
    # Docs: https://lbs.amap.com/api/webservice/guide/api/search
    url = "https://restapi.amap.com/v3/place/text"

    # Type code 050000 for restaurants (餐饮服务)
    # Combine location and keywords for better results
    query_text = f"{keywords} 餐厅" if keywords else "餐厅"

    params: dict[str, str | int] = {
        "key": settings.amap_api_key,
        "keywords": query_text,
        "city": location,
        "types": "050000",  # Restaurant category code
        "offset": min(limit, 20),  # Amap API max offset is 20
        "extensions": "all",  # Get detailed info
    }

    try:
        logger.info(
            "Calling Amap POI API for restaurants",
            tool="search_restaurants",
            location=location,
            keywords=keywords,
            limit=limit,
        )

        async with httpx.AsyncClient(trust_env=False, timeout=30.0) as client:
            response = await client.get(url, params=params)

            if response.status_code != 200:
                logger.warning(
                    "Amap POI API returned non-200 status",
                    tool="search_restaurants",
                    status_code=response.status_code,
                    response_text=response.text[:200],
                )
                return _get_mock_restaurants(location, limit)

            data = response.json()

            # Check API response status
            if data.get("status") != "1":
                info_msg = data.get("info", "Unknown error")
                logger.warning(
                    "Amap POI API error response",
                    tool="search_restaurants",
                    api_status=data.get("status"),
                    info=info_msg,
                )
                return _get_mock_restaurants(location, limit)

            # Extract POI data
            pois = data.get("pois", [])
            if not pois:
                logger.warning(
                    "Amap POI API returned no results",
                    tool="search_restaurants",
                    location=location,
                    keywords=keywords,
                )
                return _get_mock_restaurants(location, limit)

            # Parse restaurant data
            restaurants: list[dict[str, object]] = []
            for poi in pois[:limit]:
                # Extract basic info
                name = poi.get("name", "")
                address = poi.get("address", "")

                # Parse type string for cuisine (if available)
                type_str = poi.get("type", "")
                cuisine = "中餐" if type_str else "餐饮"

                # Rating might not be available in basic response
                # Default to 4.0 if not present
                rating = 4.0

                restaurants.append(
                    {
                        "name": name,
                        "address": address,
                        "rating": rating,
                        "cuisine": cuisine,
                        "price_range": "人均50-150元",  # Generic range
                    }
                )

            result: dict[str, object] = {"restaurants": restaurants}

            logger.info(
                "Amap POI restaurant search succeeded",
                tool="search_restaurants",
                location=location,
                result_count=len(restaurants),
            )
            return result

    except httpx.TimeoutException:
        logger.warning(
            "Amap POI API call timed out (>30s)",
            tool="search_restaurants",
            location=location,
        )
        return _get_mock_restaurants(location, limit)

    except Exception as e:
        logger.warning(
            "Amap POI API call failed",
            tool="search_restaurants",
            location=location,
            error_type=type(e).__name__,
            detail=str(e)[:200],
        )
        return _get_mock_restaurants(location, limit)


def _get_mock_restaurants(location: str, limit: int) -> dict[str, object]:
    """
    Get mock restaurant data as fallback.

    Args:
        location: City name
        limit: Number of results

    Returns:
        Mock restaurant data structure
    """
    # Return predefined mock data if available
    if location in MOCK_RESTAURANTS:
        restaurants = MOCK_RESTAURANTS[location][:limit]
        return {"restaurants": restaurants}

    # Generic fallback
    return {
        "restaurants": [
            {
                "name": f"{location}特色餐厅",
                "address": f"{location}市中心区",
                "rating": 4.2,
                "cuisine": "中餐",
                "price_range": "80-150元/人",
            }
        ][:limit]
    }
