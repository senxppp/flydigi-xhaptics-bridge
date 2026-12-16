@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo [1/3] Installing Python dependencies...
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto :fail

echo [2/3] Building app.exe, server.exe, k5_writer.exe...
python -I tools\build_release.py
if errorlevel 1 goto :fail

echo [3/3] Validating release directory...
python -I tools\check_release_package.py dist\release
if errorlevel 1 goto :fail

echo.
echo Release folder: dist\release
echo Release archive: dist\haptic-bridge-release-win64.zip
pause
exit /b 0

:fail
echo.
echo Build failed. Check the error messages above.
pause
exit /b 1
