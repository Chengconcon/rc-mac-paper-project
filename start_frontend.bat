@echo off
setlocal
title NS3 Factory Frontend
set "ROOT=%~dp0"

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js was not found in PATH.
    pause
    exit /b 1
)

cd /d "%ROOT%frontend"
echo Starting Vite frontend...
npm run dev -- --host 127.0.0.1 --port 4173
echo.
echo Frontend process exited with code %errorlevel%.
pause