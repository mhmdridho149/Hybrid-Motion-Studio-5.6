@echo off
chcp 65001 >nul
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
echo === Hybrid Motion Studio Production 5.6 ===
where ffmpeg >nul 2>nul || (echo FFmpeg tidak ditemukan di PATH. Pasang FFmpeg terlebih dahulu.& goto gagal)
where ffprobe >nul 2>nul || (echo FFprobe tidak ditemukan di PATH. Pastikan FFmpeg lengkap.& goto gagal)
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3.13 --version >nul 2>nul
    if not errorlevel 1 (
      py -3.13 -m venv .venv
    ) else (
      python -m venv .venv
    )
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 goto gagal
)
call .venv\Scripts\activate.bat
python -c "import sys; assert sys.version_info[:2] == (3, 13), f'Gunakan Python 3.13, terdeteksi {sys.version.split()[0]}'" || goto gagal
python -m pip install --upgrade pip || goto gagal
python -m pip install -r requirements.txt || goto gagal
python -m playwright install chromium || goto gagal
python engine\scripts\sfx_synth.py || goto gagal
python engine\scripts\generate_assets.py || goto gagal
python engine\scripts\hms_cli.py doctor || goto gagal
where node >nul 2>nul
if not errorlevel 1 (
  node --check engine\assets\particles-engine.js || goto gagal
)
python engine\scripts\check_stage_js.py || goto gagal
echo.
echo INSTALASI DASAR SELESAI. Lingkungan Python terisolasi di .venv.
echo AI subject matting opsional: jalankan 0b_pasang_matting.bat.
echo Render lokal tidak membutuhkan Remotion, Kaggle, atau Node.js.
pause
exit /b 0
:gagal
echo.
echo INSTALASI BELUM SELESAI. Periksa Python 3.13, FFmpeg PATH, dan pesan error di atas.
pause
exit /b 1
