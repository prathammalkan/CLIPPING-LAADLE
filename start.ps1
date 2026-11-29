param(
  [switch]$Daemon,
  [switch]$Production,
  [switch]$Lan,
  [switch]$Share,
  [int]$Port = 5173
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

# Refresh User + Machine PATH (Node, Python, FFmpeg, Deno, yt-dlp, Git, cloudflared)
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

# Auto-bootstrap on a brand-new PC if venv or node_modules are missing!
$pyExe = Join-Path $Root "backend\.venv\Scripts\python.exe"
$needSetup = (-not (Test-Path $pyExe)) -or (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) -or (-not (Test-Path (Join-Path $Root "motion\node_modules")))
if ($needSetup) {
  Write-Host "First-run setup detected — installing ClipForge dependencies automatically..." -ForegroundColor Yellow
  & (Join-Path $Root "setup.ps1")
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

$env:DATA_DIR = Join-Path $Root "data"
$env:MOTION_URL = "http://127.0.0.1:3000"
if (-not $env:LEMO_OPUSCAR_HOME) { $env:LEMO_OPUSCAR_HOME = Join-Path $env:USERPROFILE "lemo-opuscar" }

$logDir = Join-Path $Root "data\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

if ($Production -or $Share) {
  $distHtml = Join-Path $Root "frontend\dist\index.html"
  $needsBuild = $Production -or -not (Test-Path $distHtml)
  if (-not $needsBuild) {
    $distTime = (Get-Item $distHtml).LastWriteTimeUtc
    $newerSrc = Get-ChildItem -Path (Join-Path $Root "frontend\src"), (Join-Path $Root "frontend\public") -Recurse -File -ErrorAction SilentlyContinue |
      Where-Object { $_.LastWriteTimeUtc -gt $distTime } | Select-Object -First 1
    if ($newerSrc) { $needsBuild = $true }
  }
  if ($needsBuild) {
    Push-Location (Join-Path $Root "frontend")
    try {
      & npm.cmd run build
      if ($LASTEXITCODE -ne 0) { throw "Frontend build failed; existing services were left running." }
    } finally { Pop-Location }
  }
}

if (Test-Path (Join-Path $Root "data\pids.json")) {
  & (Join-Path $Root "stop.ps1") | Out-Null
}

Write-Host "Starting ClipForge Dual-Engine Motion Service (port 3000)..." -ForegroundColor Cyan
$pMotion = Start-Process -FilePath "node.exe" -ArgumentList "server.js" `
  -WorkingDirectory (Join-Path $Root "motion") `
  -RedirectStandardOutput (Join-Path $logDir "motion.out.log") `
  -RedirectStandardError  (Join-Path $logDir "motion.err.log") `
  -PassThru -WindowStyle Hidden

Write-Host "Starting ClipForge FastAPI Backend (port 8000)..." -ForegroundColor Cyan
$backHost = if ($Lan) { "0.0.0.0" } else { "127.0.0.1" }
$pBack = Start-Process -FilePath $pyExe -ArgumentList "-m", "uvicorn", "app.main:app", "--host", $backHost, "--port", "8000" `
  -WorkingDirectory (Join-Path $Root "backend") `
  -RedirectStandardOutput (Join-Path $logDir "backend.out.log") `
  -RedirectStandardError  (Join-Path $logDir "backend.err.log") `
  -PassThru -WindowStyle Hidden

Write-Host "Starting ClipForge PWA Frontend (port $Port)..." -ForegroundColor Cyan
$frontendMode = if ($Production -or $Share) { "preview" } else { "dev" }
$frontHost = if ($Lan) { "0.0.0.0" } else { "127.0.0.1" }
$pFront = Start-Process -FilePath "npm.cmd" -ArgumentList "run", $frontendMode, "--", "--host", $frontHost, "--port", "$Port", "--strictPort" `
  -WorkingDirectory (Join-Path $Root "frontend") `
  -RedirectStandardOutput (Join-Path $logDir "frontend.out.log") `
  -RedirectStandardError  (Join-Path $logDir "frontend.err.log") `
  -PassThru -WindowStyle Hidden

$pids = @{ motion = $pMotion.Id; backend = $pBack.Id; frontend = $pFront.Id }

function Wait-Url($url, $tries = 25) {
  for ($i = 0; $i -lt $tries; $i++) {
    try {
      $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
      if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 400) { return $true }
    } catch {}
    Start-Sleep -Milliseconds 600
  }
  return $false
}

$okM = Wait-Url "http://127.0.0.1:3000/health"
$okB = Wait-Url "http://127.0.0.1:8000/api/health"
$okF = Wait-Url "http://127.0.0.1:$Port/"

$tunnelUrl = $null
if ($Share -and $okM -and $okB -and $okF) {
  if (-not (Get-Command cloudflared -ErrorAction SilentlyContinue)) {
    if (Get-Command winget -ErrorAction SilentlyContinue) {
      Write-Host "Installing cloudflared for secure cross-device HTTPS PWA tunnel..." -ForegroundColor Yellow
      & winget install --id Cloudflare.cloudflared --exact --silent --accept-package-agreements --accept-source-agreements
      $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    }
  }
  if (Get-Command cloudflared -ErrorAction SilentlyContinue) {
    $tOut = Join-Path $logDir "tunnel.out.log"
    $tErr = Join-Path $logDir "tunnel.err.log"
    Remove-Item -Force -ErrorAction SilentlyContinue $tOut, $tErr
    $pTunnel = Start-Process -FilePath "cloudflared" -ArgumentList "tunnel", "--no-autoupdate", "--url", "http://127.0.0.1:$Port" `
      -WorkingDirectory $Root `
      -RedirectStandardOutput $tOut `
      -RedirectStandardError  $tErr `
      -PassThru -WindowStyle Hidden
    $pids.tunnel = $pTunnel.Id
    for ($i = 0; $i -lt 25; $i++) {
      Start-Sleep -Milliseconds 600
      $txt = ""
      if (Test-Path $tErr) { $txt += (Get-Content $tErr -Raw -ErrorAction SilentlyContinue) }
      if (Test-Path $tOut) { $txt += (Get-Content $tOut -Raw -ErrorAction SilentlyContinue) }
      if ($txt -match 'https://[a-zA-Z0-9-]+\.trycloudflare\.com') {
        $tunnelUrl = $Matches[0]
        break
      }
    }
  } else {
    Write-Host "WARNING: cloudflared not found. Install Cloudflare.cloudflared or use Tailscale for HTTPS PWA sharing." -ForegroundColor Yellow
  }
}

$pids | ConvertTo-Json | Set-Content (Join-Path $Root "data\pids.json")

Write-Host ""
if ($okM -and $okB -and $okF) {
  Write-Host "ClipForge Studio is LIVE!" -ForegroundColor Green
  Write-Host "  Local PWA URL:  http://localhost:$Port" -ForegroundColor Yellow
  if ($Lan) {
    $lanIp = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" } | Select-Object -First 1 -ExpandProperty IPAddress)
    if ($lanIp) { Write-Host "  LAN URL:        http://${lanIp}:$Port" -ForegroundColor Yellow }
  }
  if ($tunnelUrl) {
    Write-Host "  Cross-Device HTTPS PWA: $tunnelUrl" -ForegroundColor Green
    Write-Host "  (Open this URL on your phone, tablet, or another PC to install & run ClipForge directly!)" -ForegroundColor Gray
  }
  Write-Host "  Backend API:    http://127.0.0.1:8000/docs" -ForegroundColor Gray
  Write-Host "  Motion Engine:  http://127.0.0.1:3000/health" -ForegroundColor Gray
  Write-Host "  Logs:           $logDir" -ForegroundColor Gray
  Write-Host "  Stop all:       .\stop.ps1" -ForegroundColor Gray
  if ($Daemon) {
    Write-Host "Daemon active: keeping all services running in background..." -ForegroundColor Cyan
    while ($true) { Start-Sleep -Seconds 30 }
  }
} else {
  Write-Host "WARNING: One or more services failed to come up:" -ForegroundColor Red
  Write-Host "  Motion (:3000):   $okM"
  Write-Host "  Backend (:8000):  $okB"
  Write-Host "  Frontend (:$Port): $okF"
  throw "ClipForge startup verification failed. Check $logDir for details."
}
