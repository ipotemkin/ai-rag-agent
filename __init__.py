"""
Agent - Модульная RAG система с Telegram интерфейсом.

Архитектура:
- interface: Telegram bot и взаимодействие
- dialog_controller: Управление сессиями пользователей
- memory_manager: Формирование промптов и работа с контекстом
- ai/open_ai: OpenAI; ai/gigachat: GigaChat
- ai/proxyapi: ProxyAPI (OpenAI-совместимый API)
- cli: запуск без Telegram (`python -m cli`)
- storage: Векторная БД и хранилище пользователей
"""

__version__ = "1.0.0"

