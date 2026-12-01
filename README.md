# Anime Audio Pack Manager

A Windows 11 desktop application to **discover, inspect, extract, download
and manage anime audio tracks independently of video files**.

Get the anime video once — then obtain the English, Japanese, Chinese or
other dub audio tracks separately, and load them in VLC/MPV when watching.

---

## What it does

- **Anime Library** — import video files or whole season folders (MKV, MP4,
  AVI, MOV, WEBM, M4V, TS), assign series/season/episode numbers, edit and
  remove entries without ever touching the original files.
- **Audio Inspector** — uses FFprobe to list every audio stream in every
  episode: language, codec, channels, sample rate, bitrate, default track and
  commentary markers. Missing metadata shows as *Unknown* and can be assigned
  manually — the app **never guesses**.
- **Season-wide downloader** — pick up to two languages, pick episodes / a
  whole season / multiple seasons, and extract matching audio for every
  selected episode in a background queue with progress, retries and duplicate
  prevention.
- **Online sources** — paste a supported URL; the app lists its audio-only
  formats for confirmation and downloads only those. DRM-protected or
  login-required sources are reported, never bypassed.
- **Audio Packs** — all downloaded audio in one organized folder structure,
  with verify/repair when files are moved.
- **Player & Remux** — open an episode in your configured player, play it
  with a matching external audio file, or remux video + audio into a new MKV
  (stream-copy, originals never modified, existing subtitles and audio kept,
  language metadata added).

## Safety guarantees

- Original videos are **never** deleted, overwritten, or re-encoded.
- Audio languages come from real stream metadata; nothing is guessed.
- DRM, paywalls and authentication are never bypassed.
- Downloads never run two jobs against the same output file.
- Interrupted runs leave `.part` files that are cleaned up and never mistaken
  for complete audio.

---

## Installation (beginner-friendly)

### 1. Install Python

Download **Python 3.11 or newer** from https://www.python.org/downloads/
During installation, **tick "Add python.exe to PATH"** — this is important.

### 2. Install FFmpeg (required)

FFmpeg includes FFprobe; both are needed.

1. Download the "release full" build from https://www.gyan.dev/ffmpeg/builds/
2. Unzip it, for example to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to your PATH:
   - Press Start, type "environment variables", open "Edit the system
     environment variables" → "Environment Variables".
   - Under "User variables", select `Path` → Edit → New → `C:\ffmpeg\bin` → OK.
4. Close and reopen any terminal, then check: `ffmpeg -version`

### 3. Install yt-dlp (optional — only for online sources)

Download `yt-dlp.exe` from https://github.com/yt-dlp/yt-dlp/releases and put
it in a PATH folder (e.g. the same `C:\ffmpeg\bin`), or install with
`pip install yt-dlp`.

### 4. Set up this app

Double-click **`setup_windows.ps1`** (right-click → *Run with PowerShell*),
or in PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\setup_windows.ps1
```

The script creates a virtual environment, installs everything, checks the
external tools and runs the automated tests.

### 5. Start the app

```powershell
.venv\Scripts\activate
python main.py
```

---

## First-run quick guide

1. **Settings** → set *Anime library folder* and *Audio output folder* → Save.
   Click **Check dependencies** and make sure FFmpeg/FFprobe are OK.
2. **Add Anime** → type the series title, set the season number, click
   *Import a local folder...* and choose your episode folder.
3. **Audio Inspector** → click *Inspect all uninspected episodes*. You will
   see every episode's real audio languages.
4. **Download Manager** → choose series + season, pick up to two languages,
   tick *Select entire season*, click **Start extraction**.
5. **Player** → choose the episode, pick a downloaded language, then
   *Open episode in player*, *Play with external audio (MPV)*, or **Remux**
   to build a combined MKV.

## Player compatibility (please read)

- **VLC** and **MPV** support external audio files; other players may not.
  Not every player auto-loads external audio — MPV loads the file passed via
  `--audio-track-file`; VLC users can pick *Audio → Audio track* after adding
  the file, or use the Remux feature for a guaranteed single-file experience.
- Remux produces a **new** MKV next to your original; the original is untouched.

---

## Project structure

```
AnimeAudioPackManager/
    main.py                 GUI entry point
    setup_windows.ps1       one-click setup
    requirements.txt
    app/                    config, database (SQLite + migrations), models,
                             logging + dependency checker
    core/                   ffprobe_engine, ffmpeg_engine, audio_extractor,
                             language_detector, episode_matcher, season_manager,
                             download_manager, online_downloader, player_manager,
                             file_organizer
    ui/                     main_window + 8 screens (dashboard, library, add
                             anime, inspector, downloads, packs, player,
                             settings), dark theme
    tests/                  language, matcher, database, extraction (uses
                             locally generated test media), download queue
```

## Automated tests

```powershell
pip install pytest
pytest tests -v
```

Media tests generate their own tiny MKV files with FFmpeg's built-in tone
generators (fully legal, nothing downloaded) and are skipped automatically
when FFmpeg is absent.

## Building a standalone Windows executable

Requires Python 3.11+ and the venv from the setup script:

```powershell
.venv\Scripts\activate
pip install pyinstaller
pyinstaller --noconfirm --onedir --windowed --name "AnimeAudioPackManager" --collect-all PySide6 main.py
```

The distributable app appears in `dist\AnimeAudioPackManager\`. Ship the
whole folder (it must sit next to FFmpeg on the target machine, or set the
FFmpeg path in the app's Settings screen).

## Configuration

Settings live in `%APPDATA%\AnimeAudioPackManager\settings.json` and the
library database in `%APPDATA%\AnimeAudioPackManager\library.db`. Both are
plain files you can back up by copying.

## Legal note

Use this application only with content you are allowed to access. It does
not and will not bypass DRM, paywalls or authentication, and it is intended
for personal management of media you legitimately own.
