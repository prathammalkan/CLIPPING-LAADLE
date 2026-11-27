# Stop all ClipForge local services cleanly (kills full process trees + frees ports 3000, 8000, 5173)
$ErrorActionPreference = "SilentlyContinue"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $Root "data\pids.json"
if (Test-Path $pidFile) {
  $pids = Get-Content $pidFile | ConvertFrom-Json
  foreach ($k in @("tunnel", "motion", "backend", "frontend")) {
    $id = $pids.$k
    if ($id) {
      & taskkill /PID $id /T /F 2>$null | Out-Null
    }
  }
  Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
}
foreach ($port in @(3000, 8000, 5173, 4173)) {
  try {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
      if ($c.OwningProcess -gt 4) {
        & taskkill /PID $c.OwningProcess /T /F 2>$null | Out-Null
      }
    }
  } catch {}
}
Write-Host "Stopped ClipForge services cleanly." -ForegroundColor Green
