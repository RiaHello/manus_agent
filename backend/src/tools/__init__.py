"""
Tools module for Manus Agent.

This module contains all external tool implementations:
- temperature_search: Query weather via Amap API
- cloth_advice: Get clothing advice via DeepSeek LLM
- search_restaurants: Search restaurants via Amap POI API
- search_attractions: Search attractions via Amap POI API
- web_search: Web search via Tavily API
"""

from src.tools.cloth_advice import cloth_advice
from src.tools.search_attractions import search_attractions
from src.tools.search_restaurants import search_restaurants
from src.tools.temperature_search import temperature_search
from src.tools.web_search import web_search

__all__ = [
    "temperature_search",
    "cloth_advice",
    "search_restaurants",
    "search_attractions",
    "web_search",
]
