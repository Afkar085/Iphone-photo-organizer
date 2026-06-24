"""Determine the capture date of a photo or video.

Priority, per spec:
    1. EXIF "Date Taken" (images)
    2. QuickTime creation date (videos)
    3. File creation date (fallback for everything)

Implementation notes:
    - HEIC requires `pillow_heif` to be registered with Pillow; Pillow
      alone cannot decode HEIC, and piexif only understands JPEG/TIFF
      containers, so neither covers HEIC on its own.
    - DateTimeOriginal/DateTimeDigitized live in the Exif *sub*-IFD, not
      the top-level IFD0. Calling img.getexif() and reading it directly
      will miss these tags on photos that have them — you have to pull
      the Exif sub-IFD explicitly.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from .constants import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pillow_heif = None  # HEIC files will fall back to file creation date.

from PIL import Image

import exifread

from hachoir.parser import createParser
from hachoir.metadata import extractMetadata


_EXIF_IFD_TAG = 0x8769          # Pointer to the Exif sub-IFD in IFD0
_TAG_DATETIME_ORIGINAL = 36867
_TAG_DATETIME_DIGITIZED = 36868
_TAG_DATETIME = 306
_EXIF_DATE_FORMAT = "%Y:%m:%d %H:%M:%S"


def _parse_exif_date_string(value: str) -> dt.datetime | None:
    value = value.strip().replace("\x00", "")
    try:
        return dt.datetime.strptime(value[:19], _EXIF_DATE_FORMAT)
    except ValueError:
        return None


def _date_from_pillow(path: Path) -> dt.datetime | None:
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                return None

            exif_ifd = exif.get_ifd(_EXIF_IFD_TAG)
            for tag_id in (_TAG_DATETIME_ORIGINAL, _TAG_DATETIME_DIGITIZED):
                value = exif_ifd.get(tag_id)
                if value:
                    parsed = _parse_exif_date_string(str(value))
                    if parsed:
                        return parsed

            value = exif.get(_TAG_DATETIME)
            if value:
                parsed = _parse_exif_date_string(str(value))
                if parsed:
                    return parsed
    except Exception:
        return None
    return None


def _date_from_exifread(path: Path) -> dt.datetime | None:
    """Secondary fallback for JPEG only — exifread doesn't read HEIC."""
    try:
        with open(path, "rb") as f:
            tags = exifread.process_file(f, details=False, stop_tag="EXIF DateTimeOriginal")
        for key in ("EXIF DateTimeOriginal", "Image DateTime"):
            if key in tags:
                parsed = _parse_exif_date_string(str(tags[key]))
                if parsed:
                    return parsed
    except Exception:
        return None
    return None


def _date_from_hachoir(path: Path) -> dt.datetime | None:
    try:
        parser = createParser(str(path))
        if parser is None:
            return None
        with parser:
            metadata = extractMetadata(parser)
        if metadata is None:
            return None
        for key in ("creation_date", "last_modification"):
            if metadata.has(key):
                value = metadata.get(key)
                if isinstance(value, dt.datetime) and value.year > 1970:
                    return value
    except Exception:
        return None
    return None


def _date_from_file_creation(path: Path) -> dt.datetime:
    # On Windows, st_ctime is the file creation time (unlike Linux/macOS,
    # where it's the inode change time). This app targets Windows only.
    timestamp = path.stat().st_ctime
    return dt.datetime.fromtimestamp(timestamp)


def get_capture_date(path: Path) -> dt.datetime:
    """Return the best-known capture date for a file, falling back to
    file creation time if no embedded metadata is found or readable.
    """
    ext = path.suffix.lower()

    if ext in IMAGE_EXTENSIONS:
        date = _date_from_pillow(path)
        if date is None and ext in (".jpg", ".jpeg"):
            date = _date_from_exifread(path)
        if date:
            return date

    elif ext in VIDEO_EXTENSIONS:
        date = _date_from_hachoir(path)
        if date:
            return date

    return _date_from_file_creation(path)
