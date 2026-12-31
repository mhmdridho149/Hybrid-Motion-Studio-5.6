@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" (echo Jalankan 0_pasang.bat terlebih dahulu.& pause & exit /b 1)
call .venv\Scripts\activate.bat
echo Mengunduh model matting (default: MODNet ONNX -^> engine\assets\models\modnet.onnx).
echo Konfigurasi URL (prioritas): argumen --url, env HMS_MODNET_URL, atau engine\assets\models\matting_url.txt.
python engine\scripts\unduh_model_matting.py %*
if errorlevel 1 goto gagal
pause
exit /b 0
:gagal
echo Unduhan model matting gagal.
echo Set HMS_MODNET_URL, isi engine\assets\models\matting_url.txt, atau sediakan modnet.onnx secara manual.
pause
exit /b 1
