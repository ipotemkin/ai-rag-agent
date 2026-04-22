"""
Обработчики команд и сообщений Telegram бота.
Разделение логики обработки от основного бота.
"""

from telegram import Update
from telegram.ext import ContextTypes
import logging
from typing import Any

from .rag_service import RAGChatService

logger = logging.getLogger(__name__)


class BotHandlers:
    """Обработчики команд и сообщений бота."""
    
    def __init__(
        self,
        session_manager: Any,
        context_retriever: Any,
        response_generator: Any,
        user_db: Any,
        vector_db: Any,
        max_context_messages: int = 10,
    ) -> None:
        self.session_manager = session_manager
        self.context_retriever = context_retriever
        self.response_generator = response_generator
        self.user_db = user_db
        self.vector_db = vector_db
        self._rag = RAGChatService(
            session_manager=session_manager,
            context_retriever=context_retriever,
            response_generator=response_generator,
            user_db=user_db,
            max_context_messages=max_context_messages,
        )
        logger.info("BotHandlers инициализированы")
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /start"""
        user_id = update.effective_user.id
        user_name = update.effective_user.first_name
        
        # Создаем/обновляем пользователя в БД
        self.user_db.create_or_update_user(user_id, name=user_name)
        
        # Создаем сессию
        session = self.session_manager.get_or_create_session(user_id)
        
        welcome_message = """👋 Привет! Я AI ассистент с доступом к базе знаний.

Я могу ответить на ваши вопросы, используя информацию из внутренних документов.

📝 Просто отправьте мне свой вопрос, и я постараюсь помочь!

Команды:
/help - справка
/stats - статистика базы знаний
/clear - очистить историю диалога

Пример вопроса: "Какая корпоративная культура в компании?"
"""
        await update.message.reply_text(welcome_message)
        
        logger.info(f"Пользователь {user_id} ({user_name}) начал работу с ботом")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /help"""
        help_message = """📖 Справка по использованию бота:

🔹 Как задать вопрос:
Просто напишите свой вопрос обычным текстом. Например:
- "Какие инструменты использует команда разработки?"
- "Расскажи про политику удаленной работы"
- "Что такое корпоративная культура компании?"

🔹 Доступные команды:
/start - приветствие
/help - эта справка
/stats - статистика базы знаний
/clear - очистить историю диалога

🔹 Как работает бот:
1. Я ищу релевантную информацию в базе знаний
2. Использую найденную информацию для формирования ответа
3. Отвечаю на основе реальных документов компании

❗ Важно: Я отвечаю только на основе информации из базы знаний. Если нужной информации нет, я честно об этом сообщу.
"""
        await update.message.reply_text(help_message)
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /stats"""
        try:
            # Статистика векторной БД
            vector_stats = self.vector_db.get_stats()
            
            # Статистика пользователей
            user_count = self.user_db.get_user_count()
            
            # Статистика сессий
            active_sessions = self.session_manager.get_active_session_count()
            
            stats_message = f"""📊 Статистика:

📚 База знаний:
  • Коллекция: {vector_stats['name']}
  • Документов: {vector_stats['document_count']}

👥 Пользователи:
  • Всего пользователей: {user_count}
  • Активных сессий: {active_sessions}

✅ Бот готов отвечать на ваши вопросы!
"""
            await update.message.reply_text(stats_message)
        
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            await update.message.reply_text(f"❌ Ошибка получения статистики: {str(e)}")
    
    async def clear_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик команды /clear - очистка истории диалога"""
        user_id = update.effective_user.id
        
        session = self.session_manager.get_session(user_id)
        if session:
            session.clear_conversation_history()
            await update.message.reply_text("✅ История диалога очищена!")
        else:
            await update.message.reply_text("ℹ️ История диалога пуста.")
        
        logger.info(f"Пользователь {user_id} очистил историю")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработчик текстовых сообщений (вопросов пользователя)"""
        user_id = update.effective_user.id
        user_name = update.effective_user.first_name
        user_query = update.message.text
        
        logger.info(f"Получен вопрос от {user_name} (ID: {user_id}): {user_query}")
        
        # Отправляем индикатор "печатает..."
        await update.message.chat.send_action(action="typing")
        
        try:
            logger.info("Поиск контекста для запроса: %s", user_query)
            full_response = self._rag.process_query(
                user_id=str(user_id),
                user_name=user_name or "User",
                user_query=user_query,
            )
            await update.message.reply_text(full_response)
            
            logger.info(f"Ответ отправлен пользователю {user_id}")
        
        except Exception as e:
            logger.error(f"Ошибка обработки сообщения: {e}", exc_info=True)
            await update.message.reply_text(
                "❌ Извините, произошла ошибка при обработке вашего вопроса. Попробуйте еще раз."
            )

