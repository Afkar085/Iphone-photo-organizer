"""ImportRunner: scans the LocalSend folder and imports supported files.

Runs on a QThread so the GUI stays responsive during the import.  Every
public entry point (run) is invoked via a queued Qt signal — never
called directly from the GUI thread.
"""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from .config import Settings
from .constants import SUPPORTED_EXTENSIONS
from .file_organizer import FileOrganizer, ImportSummary, Outcome


class ImportRunner(QObject):
    # progress
    progress       = Signal(int, int, str)   # files_done, files_total, current_filename
    # result
    finished       = Signal(object)          # ImportSummary
    # error before we can even start
    start_error    = Signal(str)

    # GUI thread commands
    _cmd_run = Signal()

    def __init__(self, settings: Settings, logger: logging.Logger):
        super().__init__()
        self._settings = settings
        self._logger   = logger
        self._cmd_run.connect(self._run)

    def request_run(self) -> None:
        """Called from the GUI thread — emits the command signal so the
        actual work happens on this object's thread."""
        self._cmd_run.emit()

    # -- slot (worker thread) ------------------------------------------------

    def _run(self) -> None:
        source_dir = Path(self._settings.source_folder)
        dest_dir   = Path(self._settings.destination_folder)

        if not source_dir.exists():
            msg = f"Source folder not found:\n{source_dir}"
            self._logger.error(msg)
            self.start_error.emit(msg)
            return

        if not dest_dir.exists():
            msg = f"Destination drive not found:\n{dest_dir}"
            self._logger.error(msg)
            self.start_error.emit(msg)
            return

        # Collect candidates — only the immediate contents, not recursive.
        # LocalSend saves flat; recursing would mean processing sub-folders
        # the user may have manually created for other purposes.
        candidates: list[Path] = sorted(
            p for p in source_dir.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
        )

        total   = len(candidates)
        summary = ImportSummary()
        organizer = FileOrganizer(dest_dir, self._logger)

        self._logger.info(
            "Import started: %d file(s) found in %s", total, source_dir
        )

        for idx, file_path in enumerate(candidates, start=1):
            self.progress.emit(idx, total, file_path.name)
            result = organizer.process(file_path)

            if result.outcome == Outcome.IMPORTED_PHOTO:
                summary.photos += 1
            elif result.outcome == Outcome.IMPORTED_VIDEO:
                summary.videos += 1
            elif result.outcome == Outcome.SKIPPED:
                summary.skipped += 1
            elif result.outcome == Outcome.ERROR:
                summary.errors += 1
                summary.error_details.append(
                    f"{file_path.name}: {result.error}"
                )

            if result.folder_created:
                summary.folders_created += 1

        self._logger.info(
            "Import finished — photos: %d, videos: %d, "
            "skipped: %d, errors: %d, folders created: %d",
            summary.photos, summary.videos,
            summary.skipped, summary.errors, summary.folders_created,
        )
        self.finished.emit(summary)
