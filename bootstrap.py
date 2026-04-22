"""
Инициализация RAG-стека (векторное хранилище, LLM, сессии) без UI.
"""

import logging
from dataclasses import dataclass
from typing import Any

from config import Settings
from dialog_controller import SessionManager
from memory_manager import ContextRetriever
from storage import UserDatabase, VectorDatabase

from ai.gigachat import GigaChatClient
from ai.gigachat import GigaChatConfig, ResponseGenerator as GigaResponseGen
from ai.open_ai import OpenAIClient
from ai.open_ai import ResponseGenerator as OpenAIResponseGen
from ai.proxyapi import ProxyAPIClient
from ai.proxyapi import (
    ResponseGenerator as ProxyResponseGen,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RAGStack:
    """Собранные компоненты RAG (общие для Telegram и CLI)."""

    settings: Settings
    vector_db: VectorDatabase
    user_db: UserDatabase
    response_generator: Any
    context_retriever: ContextRetriever
    session_manager: SessionManager


def _make_response_generator(settings: Settings) -> Any:
    """Создаёт генератор ответов в зависимости от AI_PROVIDER."""
    prov: str = settings.ai_provider
    if prov == "openai":
        client = OpenAIClient(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            temperature=settings.openai_temperature,
            max_tokens=settings.openai_max_tokens,
        )
        return OpenAIResponseGen(openai_client=client)
    if prov == "gigachat":
        cfg = GigaChatConfig(
            authorization_key=settings.gigachat_authorization_key,
            model=settings.gigachat_model,
            temperature=settings.gigachat_temperature,
            max_tokens=settings.gigachat_max_tokens,
            verify_ssl=settings.gigachat_verify_ssl,
        )
        gc = GigaChatClient(config=cfg)
        return GigaResponseGen(gigachat_client=gc)
    if prov == "proxyapi":
        proxy = ProxyAPIClient(
            api_key=settings.proxyapi_api_key,
            model=settings.proxyapi_model,
            base_url=settings.proxyapi_base_url,
            temperature=settings.proxyapi_temperature,
            max_tokens=settings.proxyapi_max_tokens,
        )
        return ProxyResponseGen(proxyapi_client=proxy)
    raise ValueError(f"Неподдерживаемый AI provider: {prov}")


def build_rag_stack(settings: Settings) -> RAGStack:
    """Собирает векторную БД, LLM, ретривер и сессии."""
    logger.info("Сборка RAG-стека...")
    e_key, e_base, e_model = settings.embedding_routing()
    vector_db = VectorDatabase(
        persist_directory=settings.chroma_persist_dir,
        collection_name=settings.chroma_collection,
        api_key=e_key,
        base_url=e_base,
        embedding_model=e_model,
    )
    vector_db.get_or_create_collection()
    user_db = UserDatabase(storage_path="./user_data.json")
    response_generator = _make_response_generator(settings)
    context_retriever = ContextRetriever(
        vector_db=vector_db,
        n_results=settings.rag_n_results,
    )
    session_manager = SessionManager(
        session_timeout=settings.session_timeout,
    )
    return RAGStack(
        settings=settings,
        vector_db=vector_db,
        user_db=user_db,
        response_generator=response_generator,
        context_retriever=context_retriever,
        session_manager=session_manager,
    )
