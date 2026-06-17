@echo off
setlocal
cd /d "%~dp0backend"
if errorlevel 1 (
    echo [ERROR] backend folder not found: %~dp0backend
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\stop_backend.ps1" 2>nul
ping 127.0.0.1 -n 2 >nul

python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
