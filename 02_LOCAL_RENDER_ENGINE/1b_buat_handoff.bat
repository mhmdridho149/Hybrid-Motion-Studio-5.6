@echo off
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call .venv\Scripts\activate.bat
python "engine\scripts\hms_cli.py" handoff %*
if errorlevel 1 goto gagal
echo.
echo Handoff siap. Lampirkan HMS_TO_CLAUDE.json, naskah/catatan audit, file .srt, sidecar .words.json bila ada, dan contact sheet.
pause
exit /b 0
:gagal
echo Handoff gagal. Periksa SRT, durasi media, dan laporan audio.
pause
exit /b 1
