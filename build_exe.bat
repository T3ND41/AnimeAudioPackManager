@echo off
REM ============================================================
REM  Anime Audio Pack Manager - build a standalone .exe
REM  Produces dist\AnimeAudioPackManager\ that can run on any
REM  Windows 11 PC without Python installed.
REM ============================================================
cd /d "%~dp0"

echo == Building standalone executable ==

if exist ".venv\Scripts\python.exe" (
    set PY=.venv\Scripts\python.exe
) else (
    set PY=python
)

%PY% -m pip install pyinstaller -q
if errorlevel 1 (
    echo Could not install PyInstaller. Check the messages above.
    pause
    exit /b 1
)

%PY% -m PyInstaller --noconfirm --clean --onedir --windowed ^
    --name "AnimeAudioPackManager" ^
    --collect-all PySide6 ^
    main.py

if errorlevel 1 (
    echo Build failed - see the PyInstaller output above.
    pause
    exit /b 1
)

echo.
echo == Build complete ==
echo The portable app is in: dist\AnimeAudioPackManager\
echo.
echo To distribute it: zip that whole folder. On the target PC,
echo install FFmpeg normally (or set its path in the app's Settings).
echo.
pause