@echo off
REM Double-click launcher for Anime Audio Pack Manager (Windows)
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else (
    echo No virtual environment found - using your system Python.
    echo If this is the first run, run setup_windows.ps1 first.
    python main.py
)
if errorlevel 1 pause
