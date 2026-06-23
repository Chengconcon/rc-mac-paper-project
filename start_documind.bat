@echo off
setlocal
title NS3 Factory Documind
set "ROOT=%~dp0"

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js was not found in PATH.
    pause
    exit /b 1
)

cd /d "%ROOT%documind-main"
echo Starting Documind service...
npm start
echo.
echo Documind process exited with code %errorlevel%.
pause
