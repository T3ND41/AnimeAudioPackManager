# Anime Audio Pack Manager

A Windows 11 desktop application to **discover, inspect, extract, download
and manage anime audio tracks independently of video files**.

Get the anime video once — then obtain the English, Japanese, Chinese or
other dub audio tracks separately, and load them in VLC/MPV when watching.

| | |
|---|---|
| **Download (ZIP)** | https://github.com/T3ND41/AnimeAudioPackManager/archive/refs/heads/feature/full-application.zip |
| **Clone (recommended — self-updating)** | `git clone https://github.com/T3ND41/AnimeAudioPackManager.git` |
| **Update** | double-click `update_windows.bat` |
| **Build standalone .exe** | double-click `build_exe.bat` |

---

## Quick start (3 steps)

1. **Download & install the requirements**
   - **Python 3.11+** (3.12 recommended): https://www.python.org/downloads/ —
     tick **"Add python.exe to PATH"**
   - **FFmpeg** (includes FFprobe): https://www.gyan.dev/ffmpeg/builds/ —
     unzip to e.g. `C:\ffmpeg`, then add `C:\ffmpeg\bin` to PATH
   - **yt-dlp** (optional, online sources): https://github.com/yt-dlp/yt-dlp/releases
2. **Run setup**: right-click `setup_windows.ps1` → *Run with PowerShell*,
   or in PowerShell:
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass; .\setup_windows.ps1
   ```
3. **Launch**: double-click `run_windows.bat`

## Keeping the app updated continuously

**If you cloned with git (recommended):**

Double-click **`update_windows.bat`** any time. It pulls the latest code from
GitHub, refreshes Python packages, prints your version versus the latest,
and launches the app. One click, always current.

**If you downloaded the ZIP:**

ZIPs can't update themselves. Download the latest ZIP from the link in the
table above, or switch to git once:

```powershell
git clone https://github.com/T3ND41/AnimeAudioPackManager.git
cd AnimeAudioPackManager
Set-ExecutionPolicy -Scope Process Bypass; .\setup_windows.ps1
```

...then use `update_windows.bat` forever after.

To check your version without updating, run `python check_updates.py`.

## Standalone executable (no Python on the target PC)

Run **`build_exe.bat`** (or `python -m PyInstaller --noconfirm --clean
--onedir --windowed --name AnimeAudioPackManager --collect-all PySide6 main.py`).
The portable build appears in `dist\AnimeAudioPackManager\` — zip that folder
to distribute. FFmpeg still needs to be installed on the target machine (or
point the app at it in **Settings**).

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

## Project structure

```
AnimeAudioPackManager/
    main.py                 GUI entry point
    setup_windows.ps1       one-click setup
    update_windows.bat      one-click updater (git clone)
    build_exe.bat           standalone .exe builder
    check_updates.py        version checker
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

## Configuration

Settings live in `%APPDATA%\AnimeAudioPackManager\settings.json` and the
library database in `%APPDATA%\AnimeAudioPackManager\library.db`. Both are
plain files you can back up by copying.

## Legal note

Use this application only with content you are allowed to access. It does
not and will not bypass DRM, paywalls or authentication, and it is intended
for personal management of media you legitimately own.
