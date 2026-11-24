@echo off
chcp 65001 >nul
echo ========================================================
echo   PEM 超高压试压装备 - 设备端只读遥测 Edge Agent (Windows)
echo ========================================================
cd /d "%~dp0"
python agent.py --config config.ini --push-events
pause
