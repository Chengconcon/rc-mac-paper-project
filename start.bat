@echo off
setlocal
title NS3 Factory Startup
set "ROOT=%~dp0"
set "BACKEND_URL=http://127.0.0.1:8000/api/status"
set "DOCUMIND_URL=http://127.0.0.1:4100/health"

echo.
echo ================================================
echo   NS3 Factory Startup
echo   Backend  : http://127.0.0.1:8000
echo   Documind : http://127.0.0.1:4100
echo   Frontend : http://127.0.0.1:4173
echo   Note     : first backend startup may take 10-20 seconds
echo ================================================
echo.

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js was not found in PATH.
    pause
    exit /b 1
)

call :check_backend
if defined BACKEND_READY (
    echo [1/3] Backend already running.
) else (
    echo [1/3] Starting backend...
    start "NS3 Factory Backend" "%ROOT%start_backend.bat"
)

echo [wait] Waiting for backend health check...
call :wait_backend

call :check_documind
if defined DOCUMIND_READY (
    echo [2/3] Documind already running.
) else (
    echo [2/3] Starting Documind...
    start "NS3 Factory Documind" "%ROOT%start_documind.bat"
)

echo [wait] Waiting for Documind health check...
call :wait_documind

if defined BACKEND_READY (
    echo [3/3] Starting frontend...
) else (
    echo [3/3] Starting frontend while backend continues warming up...
)
start "NS3 Factory Frontend" "%ROOT%start_frontend.bat"

echo.
echo Open http://127.0.0.1:4173 in your browser.
if not defined BACKEND_READY echo If the page shows an initialization failure, keep the backend window open and click the UI button "重试连接" after a few seconds.
if not defined DOCUMIND_READY echo If document extraction is unavailable, keep the Documind window open and check its logs.
echo Close the spawned backend, frontend, and Documind windows to stop the services.
echo.
pause
exit /b 0

:check_backend
set "BACKEND_READY="
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing '%BACKEND_URL%' -TimeoutSec 2 ^| Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 set "BACKEND_READY=1"
exit /b 0

:wait_backend
set "BACKEND_READY="
for /l %%I in (1,1,12) do (
    powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing '%BACKEND_URL%' -TimeoutSec 2 ^| Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
    if not errorlevel 1 (
        set "BACKEND_READY=1"
        goto :backend_ready
    )
    echo [wait] Backend still starting... %%I/12
    timeout /t 1 /nobreak >nul
)

:backend_ready
if defined BACKEND_READY (
    echo [OK] Backend is ready.
) else (
    echo [WARN] Backend did not pass health check after 12 checks.
    echo [WARN] Keep the backend window open and check its logs for the real startup error.
)
exit /b 0

:check_documind
set "DOCUMIND_READY="
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing '%DOCUMIND_URL%' -TimeoutSec 2 ^| Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 set "DOCUMIND_READY=1"
exit /b 0

:wait_documind
set "DOCUMIND_READY="
for /l %%I in (1,1,12) do (
    powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing '%DOCUMIND_URL%' -TimeoutSec 2 ^| Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
    if not errorlevel 1 (
        set "DOCUMIND_READY=1"
        goto :documind_ready
    )
    echo [wait] Documind still starting... %%I/12
    timeout /t 1 /nobreak >nul
)

:documind_ready
if defined DOCUMIND_READY (
    echo [OK] Documind is ready.
) else (
    echo [WARN] Documind did not pass health check after 12 checks.
    echo [WARN] Keep the Documind window open and check its logs for the real startup error.
)
exit /b 0

