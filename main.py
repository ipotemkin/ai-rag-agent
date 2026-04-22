"""
Главная точка входа в приложение.
Инициализирует все компоненты и запускает бота.
"""

import sys
import os
import logging

from config import Settings
from bootstrap import build_rag_stack
from interface import TelegramBot
from utils import setup_logging


def validate_environment():
    """Проверяет наличие необходимых файлов и настроек."""
    print("=" * 60)
    print("ПРОВЕРКА ОКРУЖЕНИЯ")
    print("=" * 60)
    
    # Проверяем наличие базы знаний
    chroma_dir = "./chroma_db"
    if not os.path.exists(chroma_dir):
        print(f"\n⚠️  ВНИМАНИЕ: Директория {chroma_dir} не найдена!")
        print("💡 Сначала загрузите документы в базу знаний:")
        print("   python -m tools.ingest_documents")
        sys.exit(1)
    
    print(f"✓ База знаний найдена: {chroma_dir}")
    print()


def initialize_components(settings: Settings):
    """
    Инициализирует все компоненты системы.
    
    Args:
        settings: Настройки приложения
        
    Returns:
        Кортеж инициализированных компонентов
    """
    logger = logging.getLogger(__name__)
    
    logger.info("Инициализация компонентов...")
    stack = build_rag_stack(settings)
    logger.info("AI-провайдер: %s", settings.ai_provider)
    logger.info("Инициализация Telegram бота...")
    telegram_bot = TelegramBot(
        token=settings.telegram_token,
        session_manager=stack.session_manager,
        context_retriever=stack.context_retriever,
        response_generator=stack.response_generator,
        user_db=stack.user_db,
        vector_db=stack.vector_db,
        max_context_messages=settings.max_context_messages,
    )
    
    logger.info("Все компоненты инициализированы успешно!")
    
    return telegram_bot


def main():
    """Главная функция запуска приложения."""
    print("=" * 60)
    print("TELEGRAM RAG BOT - ЗАПУСК")
    print("=" * 60)
    
    try:
        # 1. Настройка логирования
        setup_logging(level="INFO")
        logger = logging.getLogger(__name__)
        
        # 2. Загрузка настроек
        logger.info("Загрузка настроек...")
        try:
            settings = Settings.from_env()
        except ValueError as e:
            print(f"\n❌ ОШИБКА: {e}")
            print("\n💡 Установите переменные окружения:")
            print("   TELEGRAM_BOT_TOKEN - токен Telegram бота")
            print("   OPENAI_API_KEY - API ключ OpenAI")
            print("\nИли создайте файл .env с этими переменными.")
            sys.exit(1)
        
        # 3. Валидация настроек
        if not settings.validate():
            print("\n❌ ОШИБКА: Некорректные настройки!")
            sys.exit(1)
        
        print("✓ Настройки загружены")
        
        # 4. Проверка окружения
        validate_environment()
        
        # 5. Инициализация компонентов
        print("=" * 60)
        print("ИНИЦИАЛИЗАЦИЯ КОМПОНЕНТОВ")
        print("=" * 60)
        
        telegram_bot = initialize_components(settings)
        
        print("\n✅ Все компоненты инициализированы!")
        print("=" * 60)
        
        # 6. Запуск бота
        print("\n💬 Найдите своего бота в Telegram и начните диалог!")
        print("🛑 Для остановки нажмите Ctrl+C\n")
        
        telegram_bot.run()
    
    except KeyboardInterrupt:
        print("\n\n🛑 Бот остановлен пользователем")
        sys.exit(0)
    
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

