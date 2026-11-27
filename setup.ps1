param(
  [switch]$WithDemucs,
  [switch]$WithKokoro,
  [switch]$SkipBrowser,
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

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "  ClipForge Studio - Zero-Friction Setup (Win) " -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan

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

Write-Host "`n[1/5] Checking system tools (Python, Node.js, FFmpeg, Deno)..." -ForegroundColor Cyan
Ensure-WinGetTool "python" "Python.Python.3.12" "Python 3.12"
Ensure-WinGetTool "node" "OpenJS.NodeJS.LTS" "Node.js LTS"
Ensure-WinGetTool "ffmpeg" "Gyan.FFmpeg" "FFmpeg Full"
Ensure-WinGetTool "deno" "DenoLand.Deno" "Deno JS Runtime"

# Ensure data directories exist
foreach ($sub in @("jobs", "motion", "neon_jobs", "voice_previews", "captions_lab", "audio_clean", "logs", "models\kokoro")) {
  New-Item -ItemType Directory -Force -Path (Join-Path $Root "data\$sub") | Out-Null
}

Write-Host "`n[2/5] Setting up Python backend virtual environment..." -ForegroundColor Cyan
$venvDir = Join-Path $Root "backend\.venv"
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
  & uv pip install --python $pyExe -r (Join-Path $Root "backend\requirements.txt")
  & uv pip install --python $pyExe -U "yt-dlp[default]"
  if ($WithDemucs) {
    & uv pip install --python $pyExe -r (Join-Path $Root "backend\requirements-optional.txt")
  }
} else {
  & $pyExe -m pip install --upgrade pip
  & $pyExe -m pip install -r (Join-Path $Root "backend\requirements.txt")
  & $pyExe -m pip install -U "yt-dlp[default]"
  if ($WithDemucs) {
    & $pyExe -m pip install -r (Join-Path $Root "backend\requirements-optional.txt")
  }
}
Write-Host "  [OK] Python backend ready" -ForegroundColor Green

Write-Host "`n[3/5] Installing Motion Engine dependencies (HyperFrames + GSAP + Playwright)..." -ForegroundColor Cyan
Push-Location (Join-Path $Root "motion")
try {
  & npm.cmd install --no-audit --no-fund
  if ($LASTEXITCODE -ne 0) { throw "motion npm install failed" }
  if (-not $SkipBrowser) {
    Write-Host "  Ensuring headless Chromium browser for HyperFrames & Lemo-Core..." -ForegroundColor Gray
    & npx.cmd --no-install hyperframes browser ensure 2>$null
    & npx.cmd --no-install playwright-core install chromium-headless-shell 2>$null
  }
} finally { Pop-Location }
Write-Host "  [OK] Motion Engine ready" -ForegroundColor Green

Write-Host "`n[4/5] Installing & building PWA Frontend..." -ForegroundColor Cyan
Push-Location (Join-Path $Root "frontend")
try {
  & npm.cmd install --no-audit --no-fund
  if ($LASTEXITCODE -ne 0) { throw "frontend npm install failed" }
  & npm.cmd run build
  if ($LASTEXITCODE -ne 0) { throw "frontend build failed" }
} finally { Pop-Location }
Write-Host "  [OK] PWA Frontend built" -ForegroundColor Green

if ($WithKokoro) {
  Write-Host "`n[Optional] Downloading Kokoro ONNX offline studio voices..." -ForegroundColor Cyan
  $kokoroDir = Join-Path $Root "data\models\kokoro"
  $onnxUrl = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
  $voicesUrl = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
  if (-not (Test-Path (Join-Path $kokoroDir "kokoro-v1.0.onnx"))) {
    Invoke-WebRequest -Uri $onnxUrl -OutFile (Join-Path $kokoroDir "kokoro-v1.0.onnx")
  }
  if (-not (Test-Path (Join-Path $kokoroDir "voices-v1.0.bin"))) {
    Invoke-WebRequest -Uri $voicesUrl -OutFile (Join-Path $kokoroDir "voices-v1.0.bin")
  }
  Write-Host "  [OK] Kokoro ONNX voices ready" -ForegroundColor Green
}

Write-Host "`n[5/5] Checking environment config (.env.local / .env)..." -ForegroundColor Cyan
$envFiles = @(".env.local", "env.local", ".env") | Where-Object { Test-Path (Join-Path $Root $_) }
if (-not $envFiles) {
  Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env.local")
  Write-Host "  [CREATED] .env.local from .env.example — paste your Gemini/Groq keys in .env.local or Settings UI." -ForegroundColor Yellow
} else {
  Write-Host "  [OK] Found env file(s): $($envFiles -join ', ')" -ForegroundColor Green
}

Write-Host "`nSetup complete! Launch ClipForge anytime with:" -ForegroundColor Green
Write-Host "  .\start.ps1             # Local desktop PWA (http://localhost:5173)" -ForegroundColor Yellow
Write-Host "  .\start.ps1 -Share      # Public HTTPS PWA link for phone / other PC" -ForegroundColor Yellow
Write-Host "  .\start.ps1 -Lan        # Same-WiFi LAN access" -ForegroundColor Yellow
