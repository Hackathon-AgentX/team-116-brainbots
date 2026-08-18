@echo off
echo.
echo =========================================
echo   HealthGuard AI - Startup
echo =========================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found in PATH.
    pause
    exit /b 1
)

:: Start backend
echo [1/2] Starting Backend on http://localhost:8000 ...
start "HealthGuard Backend" cmd /k "cd /d %~dp0backend && python -m uvicorn main:app --reload --port 8000"

:: Wait 3 seconds for backend to init
timeout /t 3 /nobreak >nul

:: Start frontend using node directly (avoids PATH issues on Windows)
echo [2/2] Starting Frontend on http://localhost:5173 ...
start "HealthGuard Frontend" cmd /k "cd /d %~dp0frontend && \"C:\Program Files\nodejs\node.exe\" node_modules/vite/bin/vite.js --port 5173"

:: Wait for Vite to boot
timeout /t 5 /nobreak >nul

echo.
echo =========================================
echo   READY!
echo   Frontend : http://localhost:5173
echo   Backend  : http://localhost:8000
echo   API Docs : http://localhost:8000/docs
echo =========================================
echo.

:: Open browser
start http://localhost:5173
