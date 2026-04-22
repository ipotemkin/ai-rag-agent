"""
Файл истории диалога CLI (между процессами `cli ask` / перезапусками).
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from dialog_controller import SessionManager

_DEFAULT_NAME: str = ".rag_cli_conversation.json"
_VERSION: int = 1
logger: logging.Logger = logging.getLogger(__name__)


def _path() -> Path:
    return Path(_DEFAULT_NAME).resolve()


def _read_turns() -> List[Dict[str, str]]:
    p: Path = _path()
    if not p.is_file():
        return []
    try:
        raw: Any = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        logger.warning("Не удалось прочитать %s: %s", p, e)
        return []
    if not isinstance(raw, dict):
        return []
    items: Any = raw.get("turns", [])
    if not isinstance(items, list):
        return []
    out: List[Dict[str, str]] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        r: str = str(it.get("role", "user"))
        c: str = str(it.get("content", ""))
        out.append({"role": r, "content": c})
    return out


def restore_into_session(
    sm: SessionManager,
    user_id: str,
) -> None:
    """Поднимает историю из файла в сессию CLI."""
    turns: List[Dict[str, str]] = _read_turns()
    if not turns:
        return
    session = sm.get_or_create_session(user_id)
    session.rehydrate_conversation(turns)
    logger.info("CLI: восстановлена история (%d реплик).", len(turns))


def save_session(sm: SessionManager, user_id: str) -> None:
    """Сохраняет историю сессии user_id в файл."""
    session = sm.get_session(user_id)
    if not session:
        return
    conv: List[Dict[str, str]] = session.get_conversation_history(
        max_messages=None,
        include_timestamps=False,
    )
    p: Path = _path()
    try:
        payload: Dict[str, Any] = {
            "version": _VERSION,
            "turns": conv,
        }
        p.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as e:
        logger.warning("Не удалось записать %s: %s", p, e)


def clear_file() -> None:
    """Удаляет файл истории, если он есть."""
    p: Path = _path()
    if p.is_file():
        try:
            p.unlink()
        except OSError as e:
            logger.warning("Не удалось удалить %s: %s", p, e)
