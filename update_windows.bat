@echo off
REM ============================================================
REM  Anime Audio Pack Manager - one-click updater
REM  Run this file (double-click) any time to get the latest version.
REM ============================================================
cd /d "%~dp0"

echo == Checking where you got this app from... ==

REM Git-based installs (recommended) can update themselves:
git rev-parse --is-inside-work-tree >nul 2>&1
if errorlevel 1 goto NOGIT

echo == Updating from GitHub ==
git pull
if errorlevel 1 (
    echo.
    echo Update failed - you may have local changes, or no internet.
    echo Your current version still works; nothing was broken.
    pause
    goto DEPS
)

echo == Update downloaded successfully. ==

:DEPS
echo.
echo == Refreshing Python packages ==
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt -q
) else (
    python -m pip install -r requirements.txt -q
)
if errorlevel 1 (
    echo Could not refresh packages - check the messages above.
    pause
)

echo.
echo == Version check ===
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" check_updates.py
) else (
    python check_updates.py
)

echo.
echo == Done. Launching the app... ==
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else (
    python main.py
)
pause
exit /b 0

:NOGIT
echo This copy was downloaded as a ZIP, so it cannot update itself.
echo.
echo Recommended: switch to a git clone once and update forever:
echo    git clone https://github.com/T3ND41/AnimeAudioPackManager.git
echo    cd AnimeAudioPackManager
echo    .\setup_windows.ps1
echo.
echo Or re-download the latest ZIP any time:
echo    https://github.com/T3ND41/AnimeAudioPackManager/archive/refs/heads/feature/full-application.zip
echo.
pause
exit /b 1
