"""
Точка входа CLI: ask, чат, статистика, очистка сессии.
"""

import argparse
import os
import sys
from typing import NoReturn, Optional, Sequence

from bootstrap import RAGStack, build_rag_stack
from . import history_store
from config import Settings
from interface.rag_service import RAGChatService
from utils import setup_logging

CLI_USER_ID: str = "cli"
CLI_NAME: str = "CLI"
EXIT_ERR: int = 1
EXIT_OK: int = 0


def _fail(msg: str) -> NoReturn:
    print(msg, file=sys.stderr)
    raise SystemExit(EXIT_ERR)


def _load_stack() -> RAGStack:
    try:
        settings = Settings.from_env(for_telegram_bot=False)
    except ValueError as e:
        _fail(f"Конфигурация: {e}")
    if not settings.validate(require_telegram=False):
        _fail(
            "Некорректные настройки. "
            "Проверьте .env (AI-provider, API-ключи, Chroma)."
        )
    path: str = os.path.abspath(settings.chroma_persist_dir)
    if not os.path.isdir(path):
        _fail(
            f"Каталог базы знаний не найден: {path}\n"
            "Сначала загрузите документы: "
            "python -m tools.ingest_documents"
        )
    return build_rag_stack(settings)


def _build_service(stack: RAGStack) -> RAGChatService:
    s: Settings = stack.settings
    return RAGChatService(
        session_manager=stack.session_manager,
        context_retriever=stack.context_retriever,
        response_generator=stack.response_generator,
        user_db=stack.user_db,
        max_context_messages=s.max_context_messages,
    )


def _cmd_ask(
    stack: RAGStack,
    rag: RAGChatService,
    question: str,
) -> int:
    if not question.strip():
        _fail("Пустой вопрос. Укажите: cli ask --query '...'")
    out: str = rag.process_query(CLI_USER_ID, CLI_NAME, question.strip())
    history_store.save_session(stack.session_manager, CLI_USER_ID)
    print(out)
    return EXIT_OK


def _print_stats(stack: RAGStack) -> int:
    vs = stack.vector_db.get_stats()
    n_users: int = stack.user_db.get_user_count()
    active: int = stack.session_manager.get_active_session_count()
    print("📊 Статистика")
    print("  База знаний (коллекция):", vs["name"])
    print("  Документов:", vs["document_count"])
    print("  Пользователей в user_db:", n_users)
    print("  Активных сессий в памяти:", active)
    return EXIT_OK


def _cmd_clear_session(stack: RAGStack) -> int:
    history_store.clear_file()
    sm = stack.session_manager
    sid: str = CLI_USER_ID
    session = sm.get_session(sid)
    if not session:
        print("История на диске сброшена (сессия в RAM не была).")
        return EXIT_OK
    session.clear_conversation_history()
    print("История диалога CLI очищена (память и файл).")
    return EXIT_OK


def _run_repl(stack: RAGStack, rag: RAGChatService) -> int:
    print(
        "Режим чата. История шагов (между запусками) в "
        ".rag_cli_conversation.json. "
        "Команды: /exit, /stats, /clear, /help. Вопрос — обычной строкой."
    )
    while True:
        try:
            line: str = input("rag> ").rstrip()
        except (EOFError, KeyboardInterrupt):
            print()
            return EXIT_OK
        if not line:
            continue
        low: str = line.lower()
        if low in ("/exit", "exit", "quit", ":q"):
            return EXIT_OK
        if low == "/stats":
            _print_stats(stack)
            continue
        if low == "/clear":
            _cmd_clear_session(stack)
            continue
        if low == "/help":
            print("Вопрос — текстом. /exit — выход.")
            continue
        out: str = rag.process_query(CLI_USER_ID, CLI_NAME, line)
        history_store.save_session(stack.session_manager, CLI_USER_ID)
        print(out)
        print()


def _parse(
    argv: Optional[Sequence[str]],
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="RAG-агент: запросы к базе знаний без Telegram.",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="только ERROR в логах",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_ask = sub.add_parser("ask", help="один вопрос и ответ")
    p_ask.add_argument(
        "--query",
        "-Q",
        required=True,
        metavar="TEXT",
        help="текст вопроса",
    )
    sub.add_parser("chat", help="интерактивный REPL")
    sub.add_parser("stats", help="статистика векторной БД")
    sub.add_parser("clear", help="сбросить историю сессии CLI")
    a: Sequence[str] = sys.argv[1:] if argv is None else argv
    return parser.parse_args(list(a))


def run(argv: Optional[Sequence[str]] = None) -> int:
    """Парсит argv и запускает подкоманду."""
    ns = _parse(argv)
    log_level: str = "ERROR" if ns.quiet else "INFO"
    setup_logging(level=log_level, file_dir="./logs")
    stack: RAGStack = _load_stack()
    cmd: str = ns.command
    if cmd in ("ask", "chat"):
        history_store.restore_into_session(
            stack.session_manager,
            CLI_USER_ID,
        )
    if cmd == "ask":
        rag = _build_service(stack)
        return _cmd_ask(stack, rag, ns.query)
    if cmd == "stats":
        return _print_stats(stack)
    if cmd == "clear":
        return _cmd_clear_session(stack)
    if cmd == "chat":
        rag = _build_service(stack)
        return _run_repl(stack, rag)
    _fail(f"Неизвестная команда: {cmd}")
