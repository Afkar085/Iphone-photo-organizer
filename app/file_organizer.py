"""Move one source file to the correct year/month folder in the destination.

Duplicate detection: name-based only.  If a file with the same name
already exists at the computed destination path it is skipped — no
content-hash comparison, no scanning of the destination tree.  This is a
deliberate trade-off: the destination is never scanned (per spec), so a
full content-hash dedup would require reading potentially hundreds of
thousands of files on every import, which contradicts the "no scanning"
requirement.  iPhone photo filenames are unique by design (IMG_XXXX /
AAA_XXXX), so name-collision skipping catches the real-world case.
"""
from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path

from .constants import IMAGE_EXTENSIONS, MONTH_FOLDERS, SUPPORTED_EXTENSIONS
from .date_extractor import get_capture_date


class Outcome(Enum):
    IMPORTED_PHOTO = auto()
    IMPORTED_VIDEO = auto()
    SKIPPED        = auto()   # file already exists at destination
    UNSUPPORTED    = auto()
    ERROR          = auto()


@dataclass
class FileResult:
    outcome:     Outcome
    source:      Path
    destination: Path | None = None
    folder_created: bool     = False
    error:       str  | None = None


@dataclass
class ImportSummary:
    photos:          int       = 0
    videos:          int       = 0
    skipped:         int       = 0
    errors:          int       = 0
    folders_created: int       = 0
    error_details:   list[str] = field(default_factory=list)


class FileOrganizer:
    def __init__(self, destination_root: Path, logger: logging.Logger):
        self._destination_root = destination_root
        self._logger           = logger

    def process(self, source: Path) -> FileResult:
        ext = source.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            return FileResult(Outcome.UNSUPPORTED, source)

        try:
            capture_date  = get_capture_date(source)
            dest_dir      = self._build_dest_dir(capture_date)
            folder_created = not dest_dir.exists()
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_file     = dest_dir / source.name

            if dest_file.exists():
                self._logger.info("Skipped (already exists): %s", source.name)
                return FileResult(Outcome.SKIPPED, source,
                                  destination=dest_file,
                                  folder_created=False)

            shutil.move(str(source), str(dest_file))
            outcome = (Outcome.IMPORTED_PHOTO
                       if ext in IMAGE_EXTENSIONS else Outcome.IMPORTED_VIDEO)
            self._logger.info("Imported (%s): %s -> %s", outcome.name,
                              source.name, dest_file)
            return FileResult(outcome, source,
                              destination=dest_file,
                              folder_created=folder_created)

        except OSError as exc:
            self._logger.error("Failed to move %s: %s", source, exc)
            return FileResult(Outcome.ERROR, source, error=str(exc))

    def _build_dest_dir(self, capture_date) -> Path:
        return (self._destination_root
                / str(capture_date.year)
                / MONTH_FOLDERS[capture_date.month])
