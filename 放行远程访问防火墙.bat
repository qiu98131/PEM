@echo off
chcp 65001 >nul
echo 正在以管理员权限配置防火墙规则...

:: 自动申请管理员提权
>nul 2>&1 "%SYSTEMROOT%\system32\cacls.exe" "%SYSTEMROOT%\system32\config\system"
if '%errorlevel%' NEQ '0' (
    echo 正在请求管理员权限...
    goto UACPrompt
) else ( goto gotAdmin )

:UACPrompt
    echo Set UAC = CreateObject^("Shell.Application"^) > "%temp%\getadmin.vbs"
    echo UAC.ShellExecute "%~s0", "", "", "runas", 1 >> "%temp%\getadmin.vbs"
    "%temp%\getadmin.vbs"
    del "%temp%\getadmin.vbs"
    exit /B

:gotAdmin
    pushd "%CD%"
    CD /D "%~dp0"

echo ========================================================
echo   正在为制造管理系统放行前端(3000)与后端(8000)端口入站
echo ========================================================

:: 1. 放行 3000 端口（支持所有网络模式：域、专用、公用）
netsh advfirewall firewall delete rule name="PLM-Frontend-3000" >nul 2>&1
netsh advfirewall firewall add rule name="PLM-Frontend-3000" dir=in action=allow protocol=TCP localport=3000 profile=any description="制造管理系统前端 3000 端口远程访问"

:: 2. 放行 8000 端口（支持所有网络模式：域、专用、公用）
netsh advfirewall firewall delete rule name="PLM-Backend-8000" >nul 2>&1
netsh advfirewall firewall add rule name="PLM-Backend-8000" dir=in action=allow protocol=TCP localport=8000 profile=any description="制造管理系统后端 8000 端口远程访问"

:: 3. 放行 Node.js 和 Python 进程到所有网络配置文件
netsh advfirewall firewall set rule name="Node.js JavaScript Runtime" new profile=any >nul 2>&1
netsh advfirewall firewall set rule name="python.exe" new profile=any >nul 2>&1

echo.
echo ========================================================
echo   [成功] 防火墙入站规则已全部配置生效！
echo   Tailscale 虚拟局域网与其他电脑现在已可正常访问：
echo   - 前端系统界面：http://100.92.77.109:3000/
echo ========================================================
echo.
pause
