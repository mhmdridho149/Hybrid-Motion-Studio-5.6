@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call .venv\Scripts\activate.bat
python "engine\scripts\hms_cli.py" pratinjau %*
echo.
pause
