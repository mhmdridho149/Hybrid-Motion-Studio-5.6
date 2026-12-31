@echo off
chcp 65001 >nul
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"
set "SLUG=%~1"
if not defined SLUG set /p SLUG=Nama proyek (slug): 
if not defined SLUG goto gagal

python "engine\scripts\hms_cli.py" cek "%SLUG%"
if errorlevel 1 goto gagal
python "engine\scripts\hms_cli.py" pratinjau "%SLUG%"
if errorlevel 1 goto gagal

set "PREVIEW=%CD%\proyek\%SLUG%\pratinjau_%SLUG%.mp4"
if exist "%PREVIEW%" start "Hybrid Motion Studio Preview" "%PREVIEW%"
echo.
echo Periksa preview 540x960: framing, wajah, subtitle, timing, dan transisi.
choice /C YN /N /M "Preview sudah disetujui untuk render final? [Y/N] "
if errorlevel 2 goto batal

python "engine\scripts\hms_cli.py" render "%SLUG%"
if errorlevel 1 goto gagal
echo.
echo PRODUKSI SELESAI. Periksa hasil video, QC_REPORT.txt, dan HMS_RENDER_HANDOFF.json.
pause
endlocal
exit /b 0

:batal
echo.
echo Render final dibatalkan. Perbaiki scene_plan.json bila perlu, lalu ulangi preview.
pause
endlocal
exit /b 0

:gagal
echo.
echo PRODUKSI BERHENTI. Periksa pesan error di atas; hasil lama tidak dihapus.
pause
endlocal
exit /b 1
