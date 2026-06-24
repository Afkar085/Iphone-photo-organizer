"""Settings: persisted to JSON in %APPDATA%/iPhonePhotoImporter/."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

APP_DATA_DIR_NAME = "iPhonePhotoImporter"


def _app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / APP_DATA_DIR_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_file_path() -> Path:
    return _app_data_dir() / "settings.json"


def _default_source() -> str:
    return str(Path.home() / "Downloads" / "LocalSend")


def _default_destination() -> str:
    return r"E:\IPHONE 14 PRO\photos and videos"


@dataclass
class Settings:
    source_folder:      str = ""
    destination_folder: str = ""

    def __post_init__(self) -> None:
        if not self.source_folder:
            self.source_folder = _default_source()
        if not self.destination_folder:
            self.destination_folder = _default_destination()

    @classmethod
    def load(cls) -> "Settings":
        path = settings_file_path()
        if path.exists():
            try:
                data  = json.loads(path.read_text(encoding="utf-8"))
                known = cls.__dataclass_fields__
                return cls(**{k: v for k, v in data.items() if k in known})
            except (json.JSONDecodeError, OSError, TypeError):
                pass
        return cls()

    def save(self) -> None:
        settings_file_path().write_text(
            json.dumps(asdict(self), indent=2), encoding="utf-8"
        )
