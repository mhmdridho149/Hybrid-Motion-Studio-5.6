# Hybrid Motion Studio 5.6 — Paket Modular

Paket revisi memisahkan instruksi Claude, mesin render lokal, dan dokumentasi audit.

## Struktur

- `01_CLAUDE_SKILL/hybrid-motion-studio/` — instalasi Skill Claude: `SKILL.md`, referensi kreatif/workflow, contoh, dan helper validasi.
- `02_LOCAL_RENDER_ENGINE/` — engine Python/Playwright/Chromium/FFmpeg, aset, skrip Windows, dependensi, dan folder kerja proyek.
- `03_AUDIT_DAN_DOKUMENTASI/` — audit sumber, catatan perubahan, dan spesifikasi historis.

## Instalasi singkat (Windows 10/11 64-bit)

1. Pasang Python 3.13 64-bit dan FFmpeg full build; pastikan `ffmpeg` dan `ffprobe` dapat dipanggil dari PATH.
2. Ekstrak paket ke folder lokal yang jalurnya pendek, misalnya `C:\HybridMotionStudio`.
3. Salin folder `01_CLAUDE_SKILL/hybrid-motion-studio` ke direktori Skills Claude sesuai metode instalasi Skill yang digunakan.
4. Buka `02_LOCAL_RENDER_ENGINE`, jalankan `0_pasang.bat`, tunggu instalasi selesai.
5. Jalankan `doctor.bat`. Jangan mulai render jika diagnostik belum lulus.
6. Ikuti `02_LOCAL_RENDER_ENGINE/PANDUAN_LAPTOP.md` untuk menyiapkan media, handoff, scene plan, preview, render, dan QC.

## Catatan kompatibilitas

- Rilis paket, engine, dan skill: **5.6**.
- Kontrak `scene_plan.json`: **5.6**, aditif atas 5.4. Rencana 5.2–5.4 tetap dimuat apa adanya; rencana yang memakai field 5.6 butuh engine 5.6.
- Perubahan: `RINGKASAN_PEMBARUAN.md`, `CHANGELOG.md`, `WORKFLOW_AUDIT_5.6.md`, `ENGINE_DELTA_5.6.md`.
- Runtime yang dipaketkan: Python 3.13 64-bit; virtual environment tidak disertakan. Installer membangunnya di komputer pengguna.
- FFmpeg/FFprobe dan Chromium Playwright adalah dependensi runtime eksternal; Chromium diunduh saat `0_pasang.bat` dijalankan.
- Matting AI bersifat opsional. Render dasar tidak memerlukan model matting.
- Tidak disertakan video proyek pengguna atau hasil render.

## Batas verifikasi

Rilis 5.6 diuji di Linux dengan rekaman sintetis: tes unit, render end-to-end (Chromium + FFmpeg + matting rembg), dan QC. **Belum diuji**: Windows, model MODNet, rekaman manusia asli, dan versi pustaka persis seperti di `requirements.txt`. Jalankan `doctor.bat`, lalu pratinjau singkat di komputer target sebelum produksi panjang.
