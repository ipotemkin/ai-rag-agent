"""
Общий поток RAG-ответа для разных интерфейсов (Telegram, CLI).
"""

import logging
from typing import Any, Dict, List, Optional

from dialog_controller import SessionManager
from memory_manager import ContextRetriever
from storage import UserDatabase

logger = logging.getLogger(__name__)


class RAGChatService:
    """
    Сервис: запрос к базе + генерация ответа с учётом истории сессии.
    """

    def __init__(
        self,
        session_manager: SessionManager,
        context_retriever: ContextRetriever,
        response_generator: Any,
        user_db: UserDatabase,
        max_context_messages: int = 10,
    ) -> None:
        self._sessions = session_manager
        self._retriever = context_retriever
        self._generator: Any = response_generator
        self._users = user_db
        self._max_history = max_context_messages

    def process_query(
        self,
        user_id: str,
        user_name: str,
        user_query: str,
    ) -> str:
        """
        Полный путь: БД пользователя, сессия, RAG, LLM, источники.
        """
        self._users.create_or_update_user(user_id, name=user_name)
        self._users.increment_message_count(user_id)
        session = self._sessions.get_or_create_session(user_id)
        session.add_message("user", user_query)
        documents = self._retriever.retrieve(user_query)
        conv: List[Dict[str, str]] = session.get_conversation_history(
            max_messages=self._max_history,
            include_timestamps=False,
        )
        prior: Optional[List[Dict[str, str]]] = None
        if conv:
            prior = conv[:-1]
        answer = self._generator.generate(
            query=user_query,
            context_documents=documents,
            conversation_history=prior,
        )
        session.add_message("assistant", answer)
        sources = self._retriever.get_sources(documents)
        if not sources:
            return answer
        block = "\n\n📚 Источники:\n" + "\n".join(
            f"• {src}" for src in sources
        )
        return answer + block
