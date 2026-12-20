@echo off
chcp 65001 >nul
title flydigi-xhaptics-bridge 停止
cd /d "%~dp0"
if exist "%~dp0app.exe" goto frozen

rem ---- 源码模式 ----
echo [模式] 源码停止（stop_chain.py）
python -I stop_chain.py
echo.
pause
exit /b 0

:frozen
rem ---- 发布包模式（免 Python：杀进程 + 摘除虚拟设备）----
echo [模式] 发布包停止
powershell -NoProfile -Command "Get-Process app,server,k5_writer -ErrorAction SilentlyContinue | Stop-Process -Force; Get-Process 'xHaptics Engine' -ErrorAction SilentlyContinue | Stop-Process -Force"
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "$l=(Select-String -Path 'app.ini' -Pattern '^\s*usbip\s*=' -ErrorAction SilentlyContinue | Select-Object -First 1).Line; if ($l) { ($l -split '=',2)[1].Trim() }"`) do set "USBIP=%%i"
if defined USBIP if exist "%USBIP%" (
    "%USBIP%" detach -p 1
    echo 虚拟设备已摘除。
) else (
    echo usbip 路径无效（%USBIP%），虚拟设备保持挂载，重启电脑后消失。
)
if not defined USBIP echo app.ini 未配置 usbip，虚拟设备保持挂载，重启电脑后消失。
echo 已停止。
pause
