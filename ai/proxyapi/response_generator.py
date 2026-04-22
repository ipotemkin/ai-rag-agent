"""
Генератор ответов через ProxyAPI.
"""

import logging
from typing import Dict, List, Optional

from memory_manager.rag_dialog_hints import (
    system_for_rag,
    user_closing_instruction,
)

from ai.open_ai.response_generator import (
    ResponseGenerator as OpenAIResponseGenerator,
)

from .proxyapi_client import ProxyAPIClient

logger = logging.getLogger(__name__)


class ResponseGenerator:
    """Генератор ответов на базе ProxyAPI."""

    DEFAULT_SYSTEM_PROMPT: str = (
        OpenAIResponseGenerator.DEFAULT_SYSTEM_PROMPT
    )

    def __init__(
        self,
        proxyapi_client: ProxyAPIClient,
        system_prompt: Optional[str] = None,
    ) -> None:
        self.proxyapi_client: ProxyAPIClient = proxyapi_client
        self.system_prompt: str = (
            system_prompt or self.DEFAULT_SYSTEM_PROMPT
        )
        logger.info(
            "ResponseGenerator (ProxyAPI) инициализирован"
        )

    @staticmethod
    def _format_context(context_documents: List[Dict]) -> str:
        """Текст контекста из документов RAG."""
        if not context_documents:
            return "Контекст отсутствует."
        parts: List[str] = []
        for i, doc in enumerate(context_documents, 1):
            relevance: float = doc.get("relevance", 0)
            source: str = doc.get("source", "unknown")
            text: str = doc.get("text", "")
            parts.append(
                f"Документ {i} (Источник: {source}, "
                f"Релевантность: {relevance:.2f}):\n{text}\n"
            )
        return "\n---\n".join(parts)

    def generate(
        self,
        query: str,
        context_documents: List[Dict],
        conversation_history: Optional[List[Dict]] = None,
    ) -> str:
        """Собирает ответ на основе RAG-контекста."""
        has_h: bool = bool(conversation_history)
        context: str = self._format_context(context_documents)
        hdr = "Контекст из базы знаний:\n\n"
        block: str = hdr + context + "\n\n"
        q = f"---\n\nВопрос пользователя: {query}\n\n"
        close: str = user_closing_instruction(has_h)
        tail: str = q + close
        user_prompt: str = block + tail
        sys_text: str = system_for_rag(
            self.system_prompt,
            has_h,
        )
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": sys_text}
        ]
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_prompt})
        try:
            client = self.proxyapi_client
            return client.generate_response(messages)
        except Exception as e:
            logger.error("Ошибка генерации ответа: %s", e)
            prefix = "Извините, произошла ошибка при генерации"
            return f"{prefix} ответа: {str(e)}"

    def format_response_with_sources(
        self,
        answer: str,
        sources: List[str],
    ) -> str:
        """Добавляет к ответу список источников."""
        if not sources:
            return answer
        unique_sources: List[str] = list(set(sources))
        lines = [f"• {src}" for src in unique_sources]
        src_header = "\n\n📚 Источники:\n"
        sources_text: str = src_header + "\n".join(lines)
        return answer + sources_text
