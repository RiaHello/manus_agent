"""
LLM client for DeepSeek API calls with retry logic.
"""

import asyncio
import json

import httpx

from pycore.core import get_logger
from src.core.config import settings

logger = get_logger()


class LLMClient:
    """
    DeepSeek LLM client with retry logic.

    Per backend-plugin.md rule: 禁止使用官方 SDK（如 dashscope），
    必须使用 httpx 发送 HTTP 请求。
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str = "deepseek-chat",
        max_retries: int = 3,
        timeout: float = 30.0,
    ):
        """
        Initialize LLM client.

        Args:
            api_key: DeepSeek API key (defaults to settings)
            base_url: DeepSeek base URL (defaults to settings)
            model: Model name (default: "deepseek-chat")
            max_retries: Maximum retry attempts (default: 3)
            timeout: Request timeout in seconds (default: 30.0)
        """
        self.api_key = api_key or settings.deepseek_api_key
        self.base_url = base_url or settings.deepseek_base_url
        self.model = model
        self.max_retries = max_retries
        self.timeout = timeout

        if not self.api_key:
            logger.warning(
                "DeepSeek API key not configured",
                detail="LLM calls will fail unless key is provided",
            )

    async def call(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> str:
        """
        Call DeepSeek API with retry logic.

        Args:
            messages: Chat messages in OpenAI format
            temperature: Sampling temperature (default: 0.7)
            max_tokens: Maximum tokens to generate (default: 2000)

        Returns:
            LLM response content

        Raises:
            RuntimeError: If all retries fail
        """
        if not self.api_key:
            error_msg = "DeepSeek API key not configured"
            logger.error(error_msg)
            raise RuntimeError(error_msg)

        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        last_exception: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(
                    "Calling DeepSeek API",
                    attempt=attempt,
                    max_retries=self.max_retries,
                    model=self.model,
                )

                async with httpx.AsyncClient(
                    trust_env=False, timeout=self.timeout
                ) as client:
                    response = await client.post(
                        url, headers=headers, json=payload
                    )

                    if response.status_code != 200:
                        error_detail = f"HTTP {response.status_code}: {response.text}"
                        logger.warning(
                            "DeepSeek API request failed",
                            status_code=response.status_code,
                            detail=response.text[:200],
                        )
                        raise RuntimeError(error_detail)

                    data = response.json()

                    # Extract content from response
                    # Per backend-plugin.md: 写解析逻辑前必须先打印响应结构
                    if "choices" not in data or len(data["choices"]) == 0:
                        logger.error(
                            "Invalid DeepSeek response structure",
                            response_keys=list(data.keys()),
                        )
                        raise RuntimeError(
                            f"Invalid response structure: {json.dumps(data, ensure_ascii=False)[:200]}"
                        )

                    content: str = data["choices"][0]["message"]["content"]
                    logger.info(
                        "DeepSeek API call succeeded",
                        attempt=attempt,
                        content_length=len(content),
                    )
                    return content

            except httpx.TimeoutException as e:
                last_exception = e
                logger.warning(
                    "DeepSeek API call timed out",
                    attempt=attempt,
                    max_retries=self.max_retries,
                    timeout_seconds=self.timeout,
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(1.0 * attempt)  # Exponential backoff

            except Exception as e:
                last_exception = RuntimeError(str(e))
                logger.warning(
                    "DeepSeek API call failed",
                    attempt=attempt,
                    max_retries=self.max_retries,
                    error_type=type(e).__name__,
                    detail=str(e)[:200],
                )
                if attempt < self.max_retries:
                    await asyncio.sleep(1.0 * attempt)

        # All retries failed
        error_message = (
            f"DeepSeek API call failed after {self.max_retries} retries: "
            f"{str(last_exception)}"
        )
        logger.error(error_message)
        raise RuntimeError(error_message)


# Singleton instance
_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Get or create LLM client singleton."""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
