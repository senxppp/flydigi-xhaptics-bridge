@echo off
chcp 65001 >nul
title flydigi-xhaptics-bridge 启动器
cd /d "%~dp0"
echo ============================================
echo   flydigi-xhaptics-bridge 全链路启动
echo ============================================
if exist "%~dp0app.exe" goto frozen

rem ---- 源码模式（仓库布局：需要本机 Python + hidapi）----
echo [模式] 源码运行（未检测到 app.exe，需要 Python 环境）
python -I reload_chain.py
start "自动维持器" /min python -I auto_keepalive.py
start "马达控制台" python -I motor_panel.py
rem 守护优先用 Python 3.12（hidapi 可用、探测零子进程）；换机器无此路径时退回 PATH python
rem 如需临时禁用：set NO_HOTPLUG=1 后再运行本脚本
if not "%NO_HOTPLUG%"=="1" (
    if exist "C:\Users\xpppj\AppData\Local\Programs\Python\Python312\python.exe" (
        start "热插拔重载守护" /min "C:\Users\xpppj\AppData\Local\Programs\Python\Python312\python.exe" -I hotplug_reload.py
    ) else (
        start "热插拔重载守护" /min python -I hotplug_reload.py
    )
)
echo.
echo 全链路就绪。放音乐即可。手柄关机再开机会自动重载（约 2.5 分钟）。
echo 此窗口可最小化（服务端日志在这里）。
pause
exit /b 0

:frozen
rem ---- 发布包模式（app.exe 内嵌编排：服务端→虚拟设备→引擎；keepalive/热插拔在 GUI 内）----
echo [模式] 发布包运行（app.exe 一键编排）
echo.
echo 引擎未安装/未配置时会进入「仅设备模式」：
echo   虚拟 6 Pro 照常挂载，可先用浏览器打开
echo   space_station.flydigi.com 下载引擎
echo   （WebHID 设备选择里选虚拟设备；官方下载
echo   入口需检测到 6 Pro 才会解锁）。
echo   装好后在 app.ini 填 engine / engine_dir，
echo   再运行本脚本即进入完整链路。
echo.
start "" "%~dp0app.exe"
echo 已启动 app.exe。停止请运行 Stop-全链路.bat。
pause
