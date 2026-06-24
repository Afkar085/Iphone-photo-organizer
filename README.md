# iPhone Photo Importer

A Windows desktop app that imports photos and videos from your LocalSend
folder into a `Year / Month` library on a target drive — fully offline,
no cloud, no network calls.

## What it does

- Scans your source folder for supported image and video files.
- Reads the real capture date: EXIF "Date Taken" for photos, QuickTime
  creation date for videos, falling back to file creation date when no
  embedded metadata exists.
- Moves each file into `<destination>\<year>\<MM Month>\`, creating
  folders as needed.
- Skips exact duplicates (SHA-256 content match) already in the
  destination — never overwrites, never renames.
- Shows live progress during import and a summary when done.
- Logs every session to `logs/YYYY-MM-DD.log`.

## Supported files

| Type   | Extensions                     |
|--------|--------------------------------|
| Images | `.heic` `.jpg` `.jpeg` `.png`  |
| Videos | `.mov` `.mp4` `.m4v`           |

Everything else is ignored.

## Project structure

```
iphone-photo-organizer/
├── main.py                    # Entry point
├── requirements.txt
├── build.bat                  # Builds the standalone .exe
├── app/
│   ├── config.py              # Settings (persisted to %APPDATA%)
│   ├── constants.py
│   ├── logger.py              # Session log files
│   ├── date_extractor.py      # EXIF / QuickTime / file-date logic
│   ├── file_organizer.py      # Per-file move/skip decision logic
│   ├── importer.py            # Background QThread import runner
│   └── ui/
│       ├── main_window.py     # Main app window
│       └── settings_dialog.py # Settings UI
└── logs/                      # Created automatically
```

## Running from source

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Building the standalone .exe

```bat
build.bat
```

Creates `dist\iPhonePhotoOrganizer.exe` — a single-file executable
with no Python install required.

## Settings

Open via the **Settings** button in the app:

- **Source Folder** — defaults to `%USERPROFILE%\Downloads\LocalSend`.
- **Destination Folder** — defaults to `E:\IPHONE 14 PRO\photos and videos`.

Settings are stored in `%APPDATA%\iPhonePhotoImporter\settings.json`.

## Logs

Each run appends to `logs/YYYY-MM-DD.log`, recording imports, duplicate
skips, and errors with timestamps.
