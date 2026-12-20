@echo off
setlocal

cd /d "%~dp0"

echo ====================================
echo SOC Lateral Movement Dashboard
echo ====================================

where py >nul 2>nul

if %errorlevel%==0 (
    py -3 web_gui.py
) else (
    python web_gui.py
)

pause