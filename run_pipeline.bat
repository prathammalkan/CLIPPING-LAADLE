@echo off
setlocal
cd /d "%~dp0"

echo =======================================================
echo  Timely Creation - Viral 9:16 Shorts Pipeline Launcher
echo =======================================================

if not exist ".venv\Scripts\python.exe" (
    echo [SETUP] First run detected - running setup.ps1...
    powershell -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

set "PY_EXE=.venv\Scripts\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=python"

if "%~1"=="" (
    echo Usage: run_pipeline.bat --url "https://youtu.be/VIDEO_ID"
    pause
    exit /b 0
)

"%PY_EXE%" pipeline\pipeline_engine.py %*

echo.
echo Process complete.
pause
