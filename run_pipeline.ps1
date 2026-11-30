<#
.SYNOPSIS
    Timely Creation - Viral 9:16 Shorts Generation Pipeline
.DESCRIPTION
    Auto-bootstrapping PowerShell launcher for the automated 9:16 vertical shorts generator.
#>

param(
    [Parameter(Mandatory=$false)]
    [string]$Url,

    [Parameter(Mandatory=$false)]
    [string]$Creator,

    [Parameter(Mandatory=$false)]
    [double]$SkipIntro = 0.0,

    [Parameter(Mandatory=$false)]
    [double]$SkipOutro = 0.0,

    [Parameter(Mandatory=$false)]
    [double]$PartDuration = 60.0,

    [Parameter(Mandatory=$false)]
    [string]$Device = "auto"
)

$Root = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $Root

Write-Host "=======================================================" -ForegroundColor Cyan
Write-Host "  Timely Creation - Viral 9:16 Shorts Pipeline" -ForegroundColor Cyan
Write-Host "=======================================================" -ForegroundColor Cyan

$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    Write-Host "[SETUP] First run detected — installing prerequisites via setup.ps1..." -ForegroundColor Yellow
    & (Join-Path $Root "setup.ps1")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$pyExe = if (Test-Path $venvPy) { $venvPy } else { "python" }

if (-not $Url) {
    Write-Host "Environment ready! Pass -Url to generate Shorts, e.g.:" -ForegroundColor Green
    Write-Host '  .\run_pipeline.ps1 -Url "https://youtu.be/VIDEO_ID"' -ForegroundColor Yellow
    exit 0
}

$cmdArgs = @("pipeline/pipeline_engine.py", "--url", $Url)

if ($Creator) { $cmdArgs += @("--creator", $Creator) }
if ($SkipIntro -gt 0) { $cmdArgs += @("--skip-intro", $SkipIntro) }
if ($SkipOutro -gt 0) { $cmdArgs += @("--skip-outro", $SkipOutro) }
if ($PartDuration) { $cmdArgs += @("--part-duration", $PartDuration) }
if ($Device) { $cmdArgs += @("--device", $Device) }

& $pyExe @cmdArgs
