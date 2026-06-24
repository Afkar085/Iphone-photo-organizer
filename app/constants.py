"""Application-wide constants."""
from __future__ import annotations

IMAGE_EXTENSIONS = {".heic", ".jpg", ".jpeg", ".png"}
VIDEO_EXTENSIONS = {".mov", ".mp4", ".m4v"}
SUPPORTED_EXTENSIONS = IMAGE_EXTENSIONS | VIDEO_EXTENSIONS

MONTH_FOLDERS = {
    1: "01 January", 2: "02 February", 3: "03 March", 4: "04 April",
    5: "05 May",      6: "06 June",     7: "07 July",   8: "08 August",
    9: "09 September",10:"10 October", 11:"11 November",12:"12 December",
}

APP_NAME    = "iPhone Photo Importer"
APP_VERSION = "2.0"
