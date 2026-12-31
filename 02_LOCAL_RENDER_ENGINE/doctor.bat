@echo off
chcp 65001 >nul
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"
python "engine\scripts\hms_cli.py" doctor
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" echo DIAGNOSTIK BELUM LULUS. Perbaiki item MISSING di atas sebelum render.
pause
exit /b %RC%
