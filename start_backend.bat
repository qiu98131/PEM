@echo off
title PLM Backend
echo Starting Python FastAPI backend on port 8000...
cd /d %~dp0backend
.\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
pause