@echo off
title cpolar Tunnel Launcher
chcp 65001 >nul
cd /d %~dp0
.\backend\venv\Scripts\python.exe tools\run_cpolar.py
pause