@echo off
setlocal
chcp 65001 >nul
title PLM SolidWorks 一键检入工具

echo ========================================================
echo       PLM 制造管理系统 - SolidWorks 自动检入启动中...
echo ========================================================

set SCRIPT_DIR=%~dp0
set TARGET_FILE=%~1

if exist "%SCRIPT_DIR%..\..\..\venv\Scripts\python.exe" (
    set PYTHON_EXE=%SCRIPT_DIR%..\..\..\venv\Scripts\python.exe
) else (
    set PYTHON_EXE=python
)

if "%TARGET_FILE%"=="" (
    echo [提示] 未指定图纸路径，正在连接 SolidWorks 当前活动图纸...
    "%PYTHON_EXE%" "%SCRIPT_DIR%solidworks_checkin_companion.py"
) else (
    echo [提示] 正在处理指定图纸: %TARGET_FILE%
    "%PYTHON_EXE%" "%SCRIPT_DIR%solidworks_checkin_companion.py" --file "%TARGET_FILE%"
)

if errorlevel 1 (
    echo.
    echo ========================================================
    echo [错误] 检入过程出现异常，请检查上方日志。
    echo ========================================================
    pause
) else (
    echo.
    echo [成功] 检入操作已执行完成。
)