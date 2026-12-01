# Anime Audio Pack Manager - Windows setup script
# Run in PowerShell:
#   Set-ExecutionPolicy -Scope Process Bypass; .\setup_windows.ps1

$ErrorActionPreference = "Continue"

Write-Host "== Anime Audio Pack Manager setup ==" -ForegroundColor Cyan

# 1. Python check
$ver = python --version 2>&1
if (-Not $ver -or $ver -is [System.Management.Automation.ErrorRecord]) {
    Write-Host "Python was not found. Install Python 3.11+ from https://www.python.org/downloads/" -ForegroundColor Red
    Write-Host "IMPORTANT: tick 'Add python.exe to PATH' during installation." -ForegroundColor Yellow
    exit 1
}
Write-Host "Found $ver"

# 2. Virtual environment (optional - falls back to system Python if creation fails)
$PY = "python"
if (-Not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv 2>$null
    if (Test-Path ".venv\Scripts\python.exe") {
        $PY = ".\.venv\Scripts\python.exe"
        Write-Host "Virtual environment ready."
    } else {
        Write-Host "Virtual environment could not be created." -ForegroundColor Yellow
        Write-Host "Common causes: antivirus blocking the new scripts, or the Microsoft Store edition of Python." -ForegroundColor Yellow
        Write-Host "Falling back to your normal Python installation - everything still works." -ForegroundColor Yellow
    }
} else {
    $PY = ".\.venv\Scripts\python.exe"
    Write-Host "Using existing virtual environment."
}

# 3. Python dependencies
Write-Host "Installing Python packages..."
& $PY -m pip install --upgrade pip
& $PY -m pip install -r requirements.txt
& $PY -m pip install pytest

# 4. External tools check (informative, non-blocking)
Write-Host ""
Write-Host "== Checking external tools ==" -ForegroundColor Cyan
foreach ($tool in @("ffmpeg", "ffprobe", "yt-dlp")) {
    $found = Get-Command $tool -ErrorAction SilentlyContinue
    if ($found) {
        Write-Host "  $tool : found ($($found.Source))" -ForegroundColor Green
    } else {
        Write-Host "  $tool : NOT FOUND" -ForegroundColor Yellow
        Write-Host "    -> FFmpeg/FFprobe: download from https://www.gyan.dev/ffmpeg/builds/ and add the 'bin' folder to PATH."
        Write-Host "    -> yt-dlp: download yt-dlp.exe from https://github.com/yt-dlp/yt-dlp/releases and put it in PATH."
    }
}

# 5. Automated tests (media tests skip themselves if FFmpeg is missing)
Write-Host ""
Write-Host "== Running the automated tests ==" -ForegroundColor Cyan
& $PY -m pytest tests -q

Write-Host ""
Write-Host "Setup complete. Start the app with:" -ForegroundColor Green
Write-Host "    $PY main.py"
Write-Host "Or double-click run_windows.bat"
