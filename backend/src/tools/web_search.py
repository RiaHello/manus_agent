"""
Web search tool using Tavily Search API.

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
MOCK_SEARCH_RESULTS = [
    {
        "title": "北京旅游攻略 - 必游景点推荐",
        "url": "https://example.com/beijing-travel-guide",
        "snippet": "北京是中国的首都，拥有丰富的历史文化遗产。必游景点包括故宫、长城、颐和园、天坛等。建议游玩3-5天，春秋季节最佳。",
    },
    {
        "title": "北京美食指南 - 特色小吃与餐厅推荐",
        "url": "https://example.com/beijing-food",
        "snippet": "北京烤鸭、炸酱面、豆汁、驴打滚等传统美食不容错过。推荐餐厅：全聚德、便宜坊、大董烤鸭等。",
    },
    {
        "title": "北京天气预报 - 未来一周天气",
        "url": "https://example.com/beijing-weather",
        "snippet": "北京未来一周以晴到多云为主，气温20-28°C，适合出行。早晚温差较大，注意增减衣物。",
    },
]


async def web_search(
    query: str, limit: int = 5, max_results: int | None = None
) -> dict[str, object]:
    """
    Perform web search using Tavily Search API.

    Args:
        query: Search query string
        limit: Maximum number of results (default: 5)
        max_results: Backward-compatible alias for limit

    Returns:
        dict with key:
        - results: List of search result objects (title, url, snippet)

    Raises:
        ValueError: If query is empty or limit is invalid
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    if max_results is not None:
        limit = max_results

    if limit <= 0:
        raise ValueError(f"Limit must be positive, got {limit}")

    # Check if API key is configured
    if not settings.tavily_api_key:
        logger.warning(
            "Tavily API key not configured, using mock data",
            tool="web_search",
            query=query,
        )
        return _get_mock_search_results(query, limit)

    # Tavily Search API endpoint
    # Docs: https://docs.tavily.com/docs/tavily-api/rest_api
    url = "https://api.tavily.com/search"

    payload = {
        "api_key": settings.tavily_api_key,
        "query": query,
        "max_results": min(limit, 10),  # Tavily API max is typically 10
        "search_depth": "basic",  # "basic" or "advanced"
        "include_answer": False,  # We only need search results
        "include_raw_content": False,  # Don't include full page content
    }

    try:
        logger.info(
            "Calling Tavily Search API",
            tool="web_search",
            query=query,
            limit=limit,
        )

        async with httpx.AsyncClient(trust_env=False, timeout=30.0) as client:
            response = await client.post(url, json=payload)

            if response.status_code != 200:
                logger.warning(
                    "Tavily API returned non-200 status",
                    tool="web_search",
                    status_code=response.status_code,
                    response_text=response.text[:200],
                )
                return _get_mock_search_results(query, limit)

            data = response.json()

            # Extract search results
            # Tavily response structure: {results: [{title, url, content}], ...}
            search_results = data.get("results", [])

            if not search_results:
                logger.warning(
                    "Tavily API returned no results",
                    tool="web_search",
                    query=query,
                )
                return _get_mock_search_results(query, limit)

            # Parse search results
            results: list[dict[str, object]] = []
            for item in search_results[:limit]:
                title = item.get("title", "")
                url = item.get("url", "")
                # Tavily uses "content" field for snippet
                snippet = item.get("content", "")

                results.append(
                    {
                        "title": title,
                        "url": url,
                        "snippet": snippet[:300],  # Limit snippet length
                    }
                )

            result: dict[str, object] = {"results": results}

            logger.info(
                "Tavily Search API call succeeded",
                tool="web_search",
                query=query,
                result_count=len(results),
            )
            return result

    except httpx.TimeoutException:
        logger.warning(
            "Tavily Search API call timed out (>30s)",
            tool="web_search",
            query=query,
        )
        return _get_mock_search_results(query, limit)

    except Exception as e:
        logger.warning(
            "Tavily Search API call failed",
            tool="web_search",
            query=query,
            error_type=type(e).__name__,
            detail=str(e)[:200],
        )
        return _get_mock_search_results(query, limit)


def _get_mock_search_results(query: str, limit: int) -> dict[str, object]:
    """
    Get mock search results as fallback.

    Args:
        query: Search query
        limit: Number of results

    Returns:
        Mock search result data structure
    """
    # Customize first result based on query
    customized_results = MOCK_SEARCH_RESULTS.copy()
    if customized_results:
        customized_results[0] = {
            "title": f"{query} - 搜索结果",
            "url": "https://example.com/search",
            "snippet": f"关于「{query}」的搜索结果。这是一个模拟搜索结果，真实的搜索将返回网络上的最新信息。",
        }

    return {"results": customized_results[:limit]}
