"""
Clothing advice tool using DeepSeek LLM.

Per backend-plugin.md:
- Must use httpx directly (not SDK)
- Must set trust_env=False
- Tool timeout: 30s
- Mock fallback on API failure
"""

import json
import re

from pycore.core import get_logger
from src.core.llm_client import get_llm_client

logger = get_logger()

# Mock fallback data
MOCK_ADVICE_TEMPLATES = {
    "cold": {
        "advice": "当前温度较低，建议穿保暖衣物，注意防寒保暖。",
        "clothes": ["厚外套", "毛衣", "长裤", "围巾", "手套"],
    },
    "cool": {
        "advice": "天气凉爽，建议穿长袖衬衫+薄外套，早晚温差较大注意保暖。",
        "clothes": ["长袖衬衫", "薄外套", "长裤", "运动鞋"],
    },
    "warm": {
        "advice": "天气温暖舒适，建议穿短袖衬衫+薄外套，早晚可能需要加件外套。",
        "clothes": ["短袖衬衫", "薄外套", "长裤", "运动鞋"],
    },
    "hot": {
        "advice": "天气炎热，建议穿透气轻薄衣物，注意防晒和补水。",
        "clothes": ["短袖T恤", "短裤", "凉鞋", "遮阳帽", "太阳镜"],
    },
}


async def cloth_advice(
    temperature_range: dict[str, int], weather: str
) -> dict[str, object]:
    """
    Get clothing advice based on temperature and weather.

    Args:
        temperature_range: Dict with keys "low" and "high" (e.g., {"low": 20, "high": 28})
        weather: Weather condition (e.g., "晴", "多云", "雨")

    Returns:
        dict with keys:
        - advice: Clothing advice text
        - clothes: List of recommended clothing items

    Raises:
        ValueError: If temperature_range is invalid
    """
    if "low" not in temperature_range or "high" not in temperature_range:
        raise ValueError(
            "temperature_range must contain 'low' and 'high' keys"
        )

    low_temp = temperature_range["low"]
    high_temp = temperature_range["high"]

    # Build prompt for LLM
    prompt = f"""请根据以下天气信息给出穿衣建议：

温度范围：{low_temp}°C - {high_temp}°C
天气状况：{weather}

请给出简洁实用的穿衣建议（1-2句话），并列出 3-5 项具体的衣物建议。

要求：
1. 建议要考虑温度范围和天气状况
2. 如果温差大，注意提醒早晚温差
3. 如果有雨，提醒带雨具
4. 如果温度高，提醒防晒
5. 回答格式为 JSON：
{{"advice": "穿衣建议文本", "clothes": ["衣物1", "衣物2", "衣物3"]}}
"""

    try:
        logger.info(
            "Calling DeepSeek for clothing advice",
            tool="cloth_advice",
            temp_low=low_temp,
            temp_high=high_temp,
            weather_cond=weather,
        )

        llm_client = get_llm_client()
        response = await llm_client.call(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=500,
        )

        # Parse LLM response as JSON
        # Try to extract JSON from response (LLM might wrap it in markdown)

        # Remove markdown code blocks if present
        json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find JSON object directly
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
            else:
                # Fallback to mock if no JSON found
                logger.warning(
                    "DeepSeek response does not contain JSON",
                    tool="cloth_advice",
                    response_preview=response[:200],
                )
                return _get_mock_advice(low_temp, high_temp, weather)

        result = json.loads(json_str)

        # Validate result structure
        if "advice" not in result or "clothes" not in result:
            logger.warning(
                "DeepSeek response missing required fields",
                tool="cloth_advice",
                result_keys=list(result.keys()),
            )
            return _get_mock_advice(low_temp, high_temp, weather)

        logger.info(
            "DeepSeek clothing advice call succeeded",
            tool="cloth_advice",
            clothes_count=len(result.get("clothes", [])),
        )
        return result

    except json.JSONDecodeError as e:
        logger.warning(
            "Failed to parse DeepSeek response as JSON",
            tool="cloth_advice",
            error_detail=str(e)[:200],
        )
        return _get_mock_advice(low_temp, high_temp, weather)

    except Exception as e:
        logger.warning(
            "DeepSeek clothing advice call failed",
            tool="cloth_advice",
            error_type=type(e).__name__,
            detail=str(e)[:200],
        )
        return _get_mock_advice(low_temp, high_temp, weather)


def _get_mock_advice(
    low_temp: int, high_temp: int, weather: str
) -> dict[str, object]:
    """
    Get mock clothing advice as fallback.

    Args:
        low_temp: Low temperature
        high_temp: High temperature
        weather: Weather condition

    Returns:
        Mock advice data structure
    """
    avg_temp = (low_temp + high_temp) / 2

    # Select template based on average temperature
    if avg_temp < 10:
        template = MOCK_ADVICE_TEMPLATES["cold"]
    elif avg_temp < 18:
        template = MOCK_ADVICE_TEMPLATES["cool"]
    elif avg_temp < 26:
        template = MOCK_ADVICE_TEMPLATES["warm"]
    else:
        template = MOCK_ADVICE_TEMPLATES["hot"]

    # Add weather-specific adjustments
    advice = f"当前温度 {low_temp}-{high_temp}°C，{weather}。{template['advice']}"
    clothes = list(template["clothes"])

    # Add umbrella for rainy weather
    if "雨" in weather and "雨伞" not in clothes:
        clothes.append("雨伞")

    return {"advice": advice, "clothes": clothes}
