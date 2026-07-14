"""Centralized logging: Rich terminal + timestamped file handler"""

import logging
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler

LOG_FILE = "trading_bot.log"
LOGGER_NAME = "trading_bot"

# Structured format for the file — human-readable audit trail
_FILE_FMT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_FILE_DATEFMT = "%Y-%m-%d %H:%M:%S"


def setup_logging(console: Console, *, level: int = logging.INFO) -> None:
    """Configure dual-sink logging: styled terminal + structured file."""
    logger = logging.getLogger(LOGGER_NAME)

    if logger.handlers:  # this ensures no duplicate calls
        return

    logger.setLevel(level)
    logger.propagate = False

    term = RichHandler(console=console, rich_tracebacks=True, show_path=False)
    term.setLevel(level)
    logger.addHandler(term)

    #File — full timestamps + log levels + decent audit trail
    Path(LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
    file_h = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_h.setLevel(level)
    file_h.setFormatter(logging.Formatter(_FILE_FMT, datefmt=_FILE_DATEFMT))
    logger.addHandler(file_h)
