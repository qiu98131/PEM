@echo off
title PLM Frontend
echo Starting Vue 3 frontend on port 3000...
cd /d %~dp0frontend
npm run dev
pause