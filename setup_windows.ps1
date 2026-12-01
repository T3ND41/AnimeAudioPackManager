# Anime Audio Pack Manager — Windows setup script
# Run this file by right-clicking -> "Run with PowerShell" after allowing scripts,
# or in PowerShell:  Set-ExecutionPolicy -Scope Process Bypass; .\setup_windows.ps1

$ErrorActionPreference = "Stop"

Write-Host "== Anime Audio Pack Manager setup ==" -ForegroundColor Cyan

# 1. Python check
try {
    $py = python --version 2>&1
    Write-Host "Found $py"
} catch {
    Write-Host "Python was not found. Install Python 3.11+ from https://www.python.org/downloads/ " -ForegroundColor Red
    Write-Host "IMPORTANT: tick 'Add python.exe to PATH' during installation." -ForegroundColor Yellow
    exit 1
}

# 2. Virtual environment
if (-Not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
}
Write-Host "Activating virtual environment..."
& ".\.venv\Scripts\Activate.ps1"

# 3. Python dependencies
Write-Host "Installing Python packages..."
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pytest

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

# 5. Optional quick test run
Write-Host ""
Write-Host "== Running the automated tests (skips media tests if FFmpeg is missing) =="
pytest tests\ -q

Write-Host ""
Write-Host "Setup complete. Start the app with:" -ForegroundColor Green
Write-Host "    .venv\Scripts\activate; python main.py"
