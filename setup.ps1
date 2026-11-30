param(
  [switch]$NoSystemInstall
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

function Refresh-Path {
  $m = [Environment]::GetEnvironmentVariable("Path", "Machine")
  $u = [Environment]::GetEnvironmentVariable("Path", "User")
  $env:Path = "$m;$u"
}
Refresh-Path

Write-Host "=======================================================" -ForegroundColor Cyan
Write-Host "  Timely Creation - Zero-Friction Setup (Windows)      " -ForegroundColor Cyan
Write-Host "=======================================================" -ForegroundColor Cyan

function Ensure-WinGetTool($cmdName, $wingetId, $label) {
  if (Get-Command $cmdName -ErrorAction SilentlyContinue) {
    Write-Host "  [OK] $label found" -ForegroundColor Green
    return
  }
  if ($NoSystemInstall) {
    throw "$label ($cmdName) is missing and -NoSystemInstall was passed. Install $wingetId manually."
  }
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw "$label ($cmdName) is missing and winget is unavailable. Please install $label manually."
  }
  Write-Host "  [INSTALL] Installing $label ($wingetId) via winget..." -ForegroundColor Yellow
  & winget install --id $wingetId --exact --silent --accept-package-agreements --accept-source-agreements
  Refresh-Path
  if (-not (Get-Command $cmdName -ErrorAction SilentlyContinue)) {
    Write-Host "  [WARN] $label installed; if not found yet, open a new PowerShell window or verify PATH." -ForegroundColor Yellow
  } else {
    Write-Host "  [OK] $label installed" -ForegroundColor Green
  }
}

Write-Host "`n[1/4] Checking system tools (Python, FFmpeg, Deno)..." -ForegroundColor Cyan
Ensure-WinGetTool "python" "Python.Python.3.12" "Python 3.12"
Ensure-WinGetTool "ffmpeg" "Gyan.FFmpeg" "FFmpeg Full"
Ensure-WinGetTool "deno" "DenoLand.Deno" "Deno JS Runtime"

Write-Host "`n[2/4] Setting up Python virtual environment (.venv)..." -ForegroundColor Cyan
$venvDir = Join-Path $Root ".venv"
$pyExe = Join-Path $venvDir "Scripts\python.exe"
$hasUv = [bool](Get-Command uv -ErrorAction SilentlyContinue)

if (-not (Test-Path $pyExe)) {
  if ($hasUv) {
    & uv venv $venvDir
  } else {
    & python -m venv $venvDir
  }
}

if ($hasUv) {
  & uv pip install --python $pyExe -r (Join-Path $Root "requirements.txt")
  & uv pip install --python $pyExe -U "yt-dlp[default]"
} else {
  & $pyExe -m pip install --upgrade pip
  & $pyExe -m pip install -r (Join-Path $Root "requirements.txt")
  & $pyExe -m pip install -U "yt-dlp[default]"
}
Write-Host "  [OK] Python environment ready" -ForegroundColor Green

Write-Host "`n[3/4] Checking environment config (.env.local / .env)..." -ForegroundColor Cyan
$envFiles = @(".env.local", "env.local", ".env") | Where-Object { Test-Path (Join-Path $Root $_) }
if (-not $envFiles) {
  Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env.local")
  Write-Host "  [CREATED] .env.local from .env.example — customize if needed." -ForegroundColor Yellow
} else {
  Write-Host "  [OK] Found env file(s): $($envFiles -join ', ')" -ForegroundColor Green
}

Write-Host "`n[4/4] Running pre-flight verification..." -ForegroundColor Cyan
& $pyExe (Join-Path $Root "verify_pipeline.py")

Write-Host "`nSetup complete! Run the pipeline anytime with:" -ForegroundColor Green
Write-Host '  .\run_pipeline.ps1 -Url "https://youtu.be/VIDEO_ID"' -ForegroundColor Yellow
