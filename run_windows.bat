@echo off
REM Double-click launcher for Anime Audio Pack Manager (Windows)
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo First run: please run setup_windows.ps1 first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" main.py
if errorlevel 1 pause