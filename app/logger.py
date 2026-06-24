"""Session-based logging: writes to logs/YYYY-MM-DD.log next to the app."""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path


def get_logger(base_dir: Path) -> logging.Logger:
    logs_dir = base_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"{date.today().isoformat()}.log"

    logger = logging.getLogger("iphone_organizer")
    logger.setLevel(logging.INFO)

    # Guard against duplicate handlers if get_logger() is called more
    # than once within the same process.
    if not logger.handlers:
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
