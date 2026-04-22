"""
Конфигурация логирования.
"""

import logging
import os
import sys
from typing import Optional

_LOG_FORMAT: str = (
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
_CLI_LOG_NAME: str = "rag-cli.log"


def _quiet_third_party_loggers() -> None:
    """Снижает шум httpx, telegram, chromadb."""
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)


def setup_logging(
    level: str = "INFO",
    file_dir: Optional[str] = None,
) -> None:
    """
    Настраивает root-логгер.

    Args:
        level: DEBUG, INFO, WARNING, ERROR
        file_dir: если задан, логи только в файл
            {file_dir}/rag-cli.log, без вывода в консоль (для CLI)
    """
    numeric_level: int = getattr(
        logging, level.upper(), logging.INFO
    )
    fmt: logging.Formatter = logging.Formatter(_LOG_FORMAT)
    root: logging.Logger = logging.getLogger()
    root.setLevel(numeric_level)
    for h in list(root.handlers):
        root.removeHandler(h)
    if file_dir:
        os.makedirs(file_dir, exist_ok=True)
        log_path: str = os.path.join(file_dir, _CLI_LOG_NAME)
        fh: logging.FileHandler = logging.FileHandler(
            log_path, encoding="utf-8"
        )
        fh.setLevel(numeric_level)
        fh.setFormatter(fmt)
        root.addHandler(fh)
    else:
        ch: logging.StreamHandler = logging.StreamHandler(sys.stdout)
        ch.setLevel(numeric_level)
        ch.setFormatter(fmt)
        root.addHandler(ch)
    _quiet_third_party_loggers()
    if file_dir:
        logging.info(
            "Логи CLI: %s, уровень=%s",
            os.path.join(file_dir, _CLI_LOG_NAME),
            level,
        )
    else:
        logging.info("Логирование: консоль, уровень=%s", level)

