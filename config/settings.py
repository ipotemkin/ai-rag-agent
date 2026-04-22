"""
Настройки приложения.
Централизованное управление конфигурацией.
"""

import os
from dataclasses import dataclass
from typing import Optional, Tuple
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()


@dataclass
class Settings:
    """Настройки приложения."""
    
    # Telegram
    telegram_token: str
    
    # AI Provider: "openai", "gigachat" или "proxyapi"
    ai_provider: str = "gigachat"
    
    # OpenAI
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    openai_temperature: float = 0.7
    openai_max_tokens: int = 1000
    
    # ProxyAPI (OpenAI-совместимый API, ключ: PROXYAPI_API_KEY)
    proxyapi_api_key: Optional[str] = None
    proxyapi_model: str = "openai/gpt-4o-mini"
    proxyapi_base_url: str = "https://openai.api.proxyapi.ru/v1"
    proxyapi_temperature: float = 0.7
    proxyapi_max_tokens: int = 1000
    
    # GigaChat
    gigachat_authorization_key: Optional[str] = None
    gigachat_model: str = "GigaChat"
    gigachat_temperature: float = 0.7
    gigachat_max_tokens: int = 1000
    gigachat_verify_ssl: bool = False  # False для разработки из-за самоподписанного сертификата
    
    # ChromaDB
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection: str = "documents"
    
    # RAG параметры
    rag_n_results: int = 5
    chunk_size: int = 500
    chunk_overlap: int = 100
    
    # Session управление
    session_timeout: int = 3600  # 1 час в секундах
    max_context_messages: int = 10
    
    @classmethod
    def from_env(
        cls,
        for_telegram_bot: bool = True,
    ) -> "Settings":
        """
        Создает настройки из переменных окружения.
        
        Args:
            for_telegram_bot: если False (например CLI), токен Telegram
                не обязателен.
        """
        telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN") or ""
        ai_provider: str = os.getenv("AI_PROVIDER", "openai").lower()
        
        if for_telegram_bot and not telegram_token:
            raise ValueError(
                "TELEGRAM_BOT_TOKEN не установлен. "
                "Установите переменную окружения или создайте .env файл."
            )
        
        # Проверяем наличие ключа для выбранного провайдера
        if ai_provider == "openai":
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if not openai_api_key:
                raise ValueError(
                    "OPENAI_API_KEY не установлен. "
                    "Установите переменную окружения или создайте .env файл."
                )
            gigachat_key = None
            proxyapi_key = None
        elif ai_provider == "gigachat":
            gigachat_key = os.getenv("GIGACHAT_AUTHORIZATION_KEY")
            if not gigachat_key:
                raise ValueError(
                    "GIGACHAT_AUTHORIZATION_KEY не установлен. "
                    "Установите переменную окружения или создайте .env файл."
                )
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if not openai_api_key:
                raise ValueError(
                    "OPENAI_API_KEY все еще нужен для генерации embeddings. "
                    "Установите переменную окружения или создайте .env файл."
                )
            proxyapi_key = None
        elif ai_provider == "proxyapi":
            proxyapi_key = os.getenv("PROXYAPI_API_KEY")
            if not proxyapi_key:
                raise ValueError(
                    "PROXYAPI_API_KEY не установлен. "
                    "Установите переменную окружения или создайте .env файл."
                )
            # Эмбеддинги Chroma идут через тот же ProxyAPI, ключ OpenAI не нужен
            openai_api_key = os.getenv("OPENAI_API_KEY")
            gigachat_key = None
        else:
            raise ValueError(
                f"Неподдерживаемый AI_PROVIDER: {ai_provider}. "
                "Используйте 'openai', 'gigachat' или 'proxyapi'."
            )
        
        return cls(
            telegram_token=telegram_token,
            ai_provider=ai_provider,
            openai_api_key=openai_api_key,
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            openai_embedding_model=os.getenv(
                "OPENAI_EMBEDDING_MODEL",
                "text-embedding-3-small"
            ),
            proxyapi_api_key=proxyapi_key,
            proxyapi_model=os.getenv(
                "PROXYAPI_MODEL", "openai/gpt-4o-mini"
            ),
            proxyapi_base_url=os.getenv(
                "PROXYAPI_BASE_URL", "https://openai.api.proxyapi.ru/v1"
            ),
            proxyapi_temperature=float(
                os.getenv("PROXYAPI_TEMPERATURE", "0.7")
            ),
            proxyapi_max_tokens=int(
                os.getenv("PROXYAPI_MAX_TOKENS", "1000")
            ),
            gigachat_authorization_key=gigachat_key,
            gigachat_model=os.getenv("GIGACHAT_MODEL", "GigaChat"),
            gigachat_temperature=float(os.getenv("GIGACHAT_TEMPERATURE", "0.7")),
            gigachat_max_tokens=int(os.getenv("GIGACHAT_MAX_TOKENS", "1000")),
            chroma_persist_dir=os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"),
            chroma_collection=os.getenv("CHROMA_COLLECTION", "documents"),
        )
    
    def validate(self, require_telegram: bool = True) -> bool:
        """
        Проверяет валидность настроек.
        
        Args:
            require_telegram: требовать TELEGRAM_BOT_TOKEN (бот), False — CLI
        """
        if require_telegram and not self.telegram_token:
            return False
        
        # Проверяем ключи для выбранного провайдера
        if self.ai_provider == "openai" and not self.openai_api_key:
            return False
        
        if self.ai_provider == "gigachat":
            if not self.gigachat_authorization_key:
                return False
            if not self.openai_api_key:
                return False

        if self.ai_provider == "proxyapi" and not self.proxyapi_api_key:
            return False

        # Проверяем числовые значения
        if self.rag_n_results <= 0 or self.chunk_size <= 0:
            return False
        
        if self.chunk_overlap >= self.chunk_size:
            return False

        return True

    def _embedding_model_for_proxy(self) -> str:
        """Имя модели в формате ProxyAPI: openai/<id>."""
        m: str = (self.openai_embedding_model or "").strip()
        if not m:
            return "openai/text-embedding-3-small"
        if "/" in m:
            return m
        return f"openai/{m}"

    def embedding_routing(self) -> Tuple[str, Optional[str], str]:
        """
        Параметры клиента эмбеддингов: (api_key, base_url | None, model).

        Для proxyapi — ключ и base URL от ProxyAPI; base_url None — прямой OpenAI.
        """
        if self.ai_provider == "proxyapi":
            pkey: Optional[str] = self.proxyapi_api_key
            if not pkey:
                raise ValueError("PROXYAPI_API_KEY не задан")
            pbase: str = self.proxyapi_base_url
            return (pkey, pbase, self._embedding_model_for_proxy())
        okey: Optional[str] = self.openai_api_key
        if not okey:
            raise ValueError("OPENAI_API_KEY не задан (нужен для эмбеддингов)")
        omodel: str = self.openai_embedding_model
        return (okey, None, omodel)

