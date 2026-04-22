"""
Клиент для OpenAI-совместимого API ProxyAPI.
"""

import logging
from typing import Dict, Iterator, List, Optional

from openai import OpenAI

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL: str = "https://openai.api.proxyapi.ru/v1"


class ProxyAPIClient:
    """Клиент к OpenAI-совместимому API ProxyAPI."""

    def __init__(
        self,
        api_key: str,
        model: str = "openai/gpt-4o-mini",
        base_url: str = DEFAULT_BASE_URL,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> None:
        self.model: str = model
        self.temperature: float = temperature
        self.max_tokens: int = max_tokens
        self._client: OpenAI = OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        template = (
            "ProxyAPI клиент инициализирован: модель=%s"
        )
        logger.info(template, model)

    def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """Ответ через chat completions."""
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
            )
            first = response.choices[0]
            if first.message.content is None:
                return ""
            answer: str = first.message.content
            log = "Ответ сгенерирован: %d символов"
            logger.info(log, len(answer))
            return answer
        except Exception as e:
            logger.error("Ошибка генерации ответа: %s", e)
            raise

    def generate_streaming_response(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[str]:
        """Потоковая генерация ответа."""
        try:
            stream = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta
                if delta.content is not None:
                    yield delta.content
        except Exception as e:
            err = "Ошибка streaming генерации: %s"
            logger.error(err, e)
            raise
