

Это создаст директорию `chroma_db/` с индексированными документами.

## Запуск

### 🚀 Windows (самый простой способ):

**Первый раз - установка:**
```bash
SETUP.bat
```

**Индексация документов:**
```bash
INDEX_DATA.bat
```

**Запуск бота:**
```bash
START.bat
```

### 💻 Универсальный способ:

```bash
# Из папки agent/
python main.py
```

### 🖥 CLI (без Telegram)

`TELEGRAM_BOT_TOKEN` не обязателен. Нужны ключи выбранного AI-провайдера;
для Chroma `OPENAI_API_KEY` обязателен при `gigachat`, при `proxyapi`
эмбеддинги идут через `PROXYAPI_API_KEY` (см. `.env.example`).

```bash
python -m cli --help
python -m cli stats
python -m cli ask --query "Ваш вопрос"
python -m cli chat
python -m cli clear
```

Логи CLI пишутся в `./logs/rag-cli.log` (каталог создаётся сам), в консоль
идёт только вывод команд (ответы, статистика) и сообщения об ошибках.

Контекст диалога для CLI сохраняется в `.rag_cli_conversation.json` (рядом
с запуском), чтобы вопросы через `ask` и сессии `chat` помнили предыдущие
реплики после перезапуска. Сброс: `python -m cli clear`.

### 📦 Как модуль (из корня проекта):
```bash
python -m agent
```

## Использование

1. Найдите вашего бота в Telegram
2. Отправьте `/start`
3. Задайте вопрос
4. Получите ответ на основе базы знаний!

### Команды бота:

- `/start` - начать работу
- `/help` - справка
- `/stats` - статистика системы
- `/clear` - очистить историю диалога

## Структура проекта

```
agent/
├── __init__.py
├── main.py                      # Точка входа (Telegram)
├── bootstrap.py                 # Сборка RAG-стека
├── requirements.txt             # Зависимости
├── README.md                    # Документация
│
├── cli/                         # CLI: python -m cli
│   ├── __init__.py
│   ├── __main__.py
│   ├── app.py
│   └── history_store.py        # история диалога на диске
│
├── config/                      # Конфигурация
│   ├── __init__.py
│   └── settings.py              # Настройки приложения
│
├── interface/                   # 1. Интерфейс
│   ├── __init__.py
│   ├── telegram_bot.py
│   ├── handlers.py
│   └── rag_service.py          # Общий RAG-поток
│
├── dialog_controller/           # 2. Контроллер диалогов
│   ├── __init__.py
│   ├── session_manager.py
│   └── user_context.py
│
├── memory_manager/              # 3. Менеджер памяти
│   ├── __init__.py
│   ├── prompt_builder.py
│   └── context_retriever.py
│
├── ai/                          # 4. Обработка через ИИ
│   ├── open_ai/                 # OpenAI
│   │   ├── __init__.py
│   │   ├── openai_client.py
│   │   └── response_generator.py
│   ├── gigachat/
│   └── proxyapi/
│
├── storage/                     # 5. Хранилище данных
│   ├── __init__.py
│   ├── vector_db.py
│   ├── user_db.py
│   └── document_loader.py
│
└── utils/                       # Утилиты
    ├── __init__.py
    └── logging_config.py
```

## Преимущества модульной архитектуры

✅ **Разделение ответственности** - каждый модуль решает свою задачу
✅ **Легкое тестирование** - модули независимы
✅ **Масштабируемость** - легко добавлять новые функции
✅ **Переиспользование** - модули можно использовать отдельно
✅ **Читаемость** - понятная структура кода

## Расширение функциональности

### Добавление нового интерфейса

Создайте новый обработчик в `interface/`, используя существующие компоненты:

```python
from agent.dialog_controller import SessionManager
from agent.memory_manager import ContextRetriever
from ai.open_ai import ResponseGenerator

# Ваш новый интерфейс (API, Web, CLI и т.д.)
```

### Добавление нового хранилища

Реализуйте интерфейс в `storage/` для работы с другой БД.

### Изменение модели ИИ

Измените настройки в `.env` или добавьте процессор в `ai/`.

## Логирование

Логи выводятся в консоль. Уровень логирования можно изменить в `main.py`:

```python
setup_logging(level="DEBUG")  # DEBUG, INFO, WARNING, ERROR
```

## Лицензия

Свободно используйте для обучения и коммерческих проектов.

