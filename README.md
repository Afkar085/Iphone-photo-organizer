# iPhone Photo Auto Organizer (v1)

A Windows desktop app that watches your Downloads folder for files
received via LocalSend and automatically sorts photos/videos into a
`Year / Month` library on a target drive — fully offline, no cloud, no
network calls of any kind.

## What it does

- **Launches instantly.** The window appears immediately, regardless of
  library size — indexing happens in the background, never on the GUI
  thread.
- Watches `C:\Users\<you>\Downloads` continuously, no button required.
- Waits for each incoming file to finish copying before touching it.
- Reads the real capture date: EXIF "Date Taken" for photos, QuickTime
  creation date for videos, falling back to file creation date only
  when no embedded metadata exists.
- Moves the file into `E:\IPHONE 14 PRO\photos and videos\<year>\<MM Month>\`,
  creating folders as needed.
- Skips exact duplicates (SHA-256 content match) anywhere already in the
  destination library — never overwrites, never renames.
- Shows live status (watching state, current file, running totals) and
  a single batched Windows notification once a burst of imports settles.
- Logs every session to `logs/YYYY-MM-DD.log`.

## Supported files

| Type   | Extensions |
|--------|------------|
| Images | `.heic` `.jpg` `.jpeg` `.png` |
| Videos | `.mov` `.mp4` `.m4v` |

Everything else in Downloads is ignored.

## Project structure

```
iphone-photo-organizer/
├── main.py                  # Entry point
├── requirements.txt
├── build.bat                 # Builds the standalone .exe
├── app/
│   ├── config.py              # Settings (persisted to %APPDATA%)
│   ├── constants.py
│   ├── logger.py               # Session log files
│   ├── date_extractor.py      # EXIF / QuickTime / file-date logic
│   ├── hash_index.py            # Persistent SHA-256 duplicate index
│   ├── stability.py             # "Has this file finished copying?" check
│   ├── file_organizer.py       # Per-file move/skip decision logic
│   ├── watcher.py                # watchdog-based folder monitor
│   ├── worker.py                  # Background QThread + thread pool
│   ├── startup.py                  # "Start with Windows" registry toggle
│   └── ui/
│       ├── main_window.py          # Status window + tray icon
│       └── settings_dialog.py       # Settings UI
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

This creates `dist\iPhonePhotoOrganizer.exe` — a single-file executable
with no Python install required on the target machine.

**Trade-off to know about:** `--onefile` produces one portable .exe, but
it has to self-extract to a temp folder on every launch, so cold start
is a couple seconds slower than `--onedir` mode. If startup speed
matters more than having a single file, change `--onefile` to `--onedir`
in `build.bat`.

## Startup architecture (why it doesn't block)

The duplicate-detection hash index is persisted in SQLite at
`%APPDATA%\iPhonePhotoOrganizer\hash_index.db`. On launch:

1. The window appears immediately — nothing index-related runs in the
   GUI's constructor or before `show()`.
2. A background `QThread` loads the SQLite index (fast, since it's a
   read, not a rehash) and shows **"Building photo index..."** with
   live progress (files scanned / remaining / estimated time).
3. Only files **not already in the index** (new path, or an existing
   path whose size/mtime changed) get hashed. A library that was fully
   indexed on a previous run loads near-instantly and re-hashes nothing.
4. Once indexing finishes, the **Start/Stop Watching** button enables
   and (if "Automatically start watching" is on) watching begins.
5. A **"Rebuild Index Now"** button in Settings forces a full rehash of
   the entire library. This is the *only* path that ever rescans
   everything — normal operation, including every app restart, only
   ever touches newly discovered or changed files.

All cross-thread communication between the GUI and the worker goes
through Qt signals connected with queued delivery (automatic, since the
worker lives on its own `QThread`). The worker's methods are never
called directly from the GUI thread — `moveToThread()` only affects
signal/slot routing, not direct method calls, so a direct call would
silently run on the GUI thread and block it regardless of which thread
the object was moved to.

## Settings

Open via the **Settings** button in the app window:

- **Source Folder** — defaults to `%USERPROFILE%\Downloads`.
- **Destination Folder** — defaults to `E:\IPHONE 14 PRO\photos and videos`.
- **Automatically start watching on launch**
- **Start with Windows** — adds/removes a registry entry under
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`. No admin rights
  needed.
- **Send duplicate source files to the Recycle Bin** — off by default.
  When on, a duplicate detected in Downloads is sent to the Recycle Bin
  (not permanently deleted) instead of being left in place.
- **Rebuild Index Now** — forces a full rehash of every file in the
  destination library. Use this only if the index seems out of sync
  (e.g. you manually deleted or replaced files in the library outside
  the app); normal operation never needs it.

Settings and the duplicate-hash index are stored in
`%APPDATA%\iPhonePhotoOrganizer\` — separate from wherever you put the
.exe, so they survive moving or updating the app.

## Known limitations (v1, by design)

- **Downloads catches everything, not just LocalSend.** Any image or
  video saved to Downloads by a browser, WhatsApp Web, etc. will also be
  swept into the library — there's no reliable way to tell LocalSend
  transfers apart from anything else landing in the same folder. If this
  becomes a problem, point LocalSend's save location at a dedicated
  subfolder (e.g. `Downloads\LocalSend`) and set that as the Source
  Folder instead.
- **No backfill on first run.** The watcher only reacts to files that
  arrive after it starts — it won't sweep up files already sitting in
  Downloads when you first launch the app.
- **If `E:` isn't connected when the app starts**, watching won't start
  automatically. Connect the drive, then toggle **Stop Watching** /
  **Start Watching** in the window. (Auto-retry while waiting for the
  drive is a reasonable v2 addition, deliberately left out of v1 to keep
  scope tight.)
- **Duplicate detection is content-based (SHA-256), not filename-based.**
  Two files with the same name but different content are both kept (the
  second gets ` (1)` appended); two files with identical content are
  treated as duplicates even if their filenames differ.

## Dependency notes (deviations from a literal library list)

- **`pillow-heif`** was added. Pillow cannot decode HEIC on its own, and
  `piexif` only understands JPEG/TIFF — neither covers HEIC, which is
  most of what an iPhone actually sends. Without this, every HEIC photo
  would silently fall back to file-creation-date.
- **`piexif`** was dropped. Pillow's built-in `Image.getexif()` (plus
  pulling the Exif sub-IFD for `DateTimeOriginal`) is sufficient for
  reading dates; piexif is mainly useful for *writing* EXIF, which this
  app doesn't do.
- **`hashlib` and `concurrent.futures`** are Python standard library,
  not pip packages — they don't belong in `requirements.txt` and were
  removed from it (still used directly in code).

## Logs

Each run appends to `logs/YYYY-MM-DD.log` (next to the .exe), recording
imports, duplicate skips, and errors with timestamps.
