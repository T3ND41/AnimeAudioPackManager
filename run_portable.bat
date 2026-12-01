@echo off
REM ============================================================
REM  Anime Audio Pack Manager - portable launcher
REM  Works with zero installation when the bundled folder
REM  structure below is present, and degrades gracefully when
REM  it is not.
REM
REM  Expected bundled layout (created by the release ZIP):
REM    AnimeAudioPackManager\
REM        AnimeAudioPackManager.exe   (PyInstaller build)
REM        ffmpeg\bin\ffmpeg.exe
REM        ffmpeg\bin\ffprobe.exe
REM        tools\yt-dlp.exe
REM    run_portable.bat              <- this file
REM
REM  If the exe is missing, it falls back to system Python.
REM ============================================================
setlocal
cd /d "%~dp0"

set "APP_DIR=%~dp0"
set "FFMPEG_DIR=%APP_DIR%ffmpeg\bin"
set "TOOLS_DIR=%APP_DIR%tools"

REM Make bundled tools visible to the app for this session only
if exist "%FFMPEG_DIR%\ffmpeg.exe" set "PATH=%FFMPEG_DIR%;%PATH%"
if exist "%TOOLS_DIR%\yt-dlp.exe"  set "PATH=%TOOLS_DIR%;%PATH%"

if exist "%APP_DIR%AnimeAudioPackManager.exe" (
    start "" "%APP_DIR%AnimeAudioPackManager.exe"
    exit /b 0
)

if exist "%APP_DIR%dist\AnimeAudioPackManager\AnimeAudioPackManager.exe" (
    start "" "%APP_DIR%dist\AnimeAudioPackManager\AnimeAudioPackManager.exe"
    exit /b 0
)

REM Fallback: run from source with whatever Python is available
echo No built executable found - starting from Python source.
if exist "%APP_DIR%.venv\Scripts\python.exe" (
    "%APP_DIR%.venv\Scripts\python.exe" "%APP_DIR%main.py"
) else (
    python "%APP_DIR%main.py"
)
if errorlevel 1 (
    echo.
    echo The app could not start. If Python reports a missing module,
    echo run setup_windows.ps1 first, or download the release ZIP
    echo which contains a ready-to-run build.
    pause
)
endlocal
