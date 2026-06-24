"""iPhone Photo Importer — entry point."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.config import Settings
from app.logger import get_logger


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


def main() -> int:
    base_dir = _base_dir()
    logger   = get_logger(base_dir)
    logger.info("iPhone Photo Importer starting.")

    settings = Settings.load()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    from app.ui.main_window import MainWindow
    window = MainWindow(settings, logger)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
