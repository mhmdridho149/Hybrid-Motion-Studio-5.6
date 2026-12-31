@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" (echo Jalankan 0_pasang.bat terlebih dahulu.& pause & exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install -r requirements-matting.txt
if errorlevel 1 goto gagal
echo Matting siap. Default: MODNet ONNX (ringan + presisi).
echo Taruh model modnet.onnx di engine\assets\models\modnet.onnx, atau set HMS_MODNET_URL,
echo atau biarkan fallback rembg U2-NetP (model diunduh saat pemakaian pertama).
echo Pastikan koneksi internet tersedia pada pemakaian pertama.
pause
exit /b 0
:gagal
echo Instalasi rembg gagal. Renderer tetap dapat berjalan dengan A-roll fallback.
pause
exit /b 1
