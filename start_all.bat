@echo off
title PLM System Launcher
echo ========================================================
echo    Starting PLM-ERP-MES Manufacturing Platform...
echo ========================================================

start "PLM Backend" cmd /k "cd /d %~dp0backend && .\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
start "PLM Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ========================================================
echo    Services launched in separate windows!
echo    - Frontend UI: http://localhost:3000
echo    - Backend API: http://localhost:8000/docs
echo ========================================================
echo.
pause