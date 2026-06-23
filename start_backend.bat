@echo off
setlocal
title NS3 Factory Backend
set "ROOT=%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python was not found in PATH.
    pause
    exit /b 1
)

set "PYTHON_CMD=python"
if exist "%ROOT%.venv\Scripts\python.exe" (
    set "PYTHON_CMD=%ROOT%.venv\Scripts\python.exe"
)

cd /d "%ROOT%backend"
echo Starting FastAPI backend with %PYTHON_CMD%
"%PYTHON_CMD%" -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
echo.
echo Backend process exited with code %errorlevel%.
pause
