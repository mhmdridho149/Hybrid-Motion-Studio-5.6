# Windows Local Render — Production 5.6 (Final Render Executor)

Laptop hanya mengeksekusi: auto-discovery, verifikasi sinkronisasi, Voice Marker, trim/join, compositing sesuai `scene_plan`, mix audio, encode, thumbnail, QC, handoff faktual. Desain adegan tetap di Claude; lihat `workflow-division.md`.

## Sistem

- Windows 10/11 64-bit.
- Python 3.13 64-bit direkomendasikan; runtime kompatibel Python 3.10–3.14.
- FFmpeg + FFprobe tersedia di `PATH`.
- Chromium dipasang melalui `python -m playwright install chromium`.
- Node.js 20+ hanya untuk QA JavaScript; bukan runtime render dan tidak memerlukan Remotion.

## Instalasi

1. Pasang Python, FFmpeg, dan opsional Node.js.
2. Ekstrak `02_LOCAL_RENDER_ENGINE` ke folder pendek, misalnya `C:\HybridMotionStudio`.
3. Jalankan `0_pasang.bat`. Ini memasang `numpy`, `Pillow`, `opencv-python-headless`, Playwright, Chromium, dan membangkitkan SFX/aset.
4. Untuk matting (cut-out), jalankan `0b_pasang_matting.bat`, lalu unduh model dengan `0c_unduh_model_matting.bat` (URL dikonfigurasi via env `HMS_MODNET_URL` atau `engine/assets/models/matting_url.txt`). Default engine = MODNet ONNX; fallback `rembg[cpu]` U²-NetP/MediaPipe/RVM. Paket dasar tidak memasang matting/PyTorch/MediaPipe.
5. Periksa `python engine/scripts/hms_cli.py doctor`.

Matting pertama kali memerlukan model: MODNet `modnet.onnx` (taruh manual atau set `HMS_MODNET_URL`), atau fallback U²-NetP yang diunduh otomatis (butuh internet sekali). Inferensi berikutnya berlangsung lokal. Jika model/dependensi tidak tersedia, renderer mencoba backend lain lalu A-roll tanpa cutout; bukan kegagalan wajib.

## Alur

1. **Jalur A:** Claude menghasilkan `naskah_final.md` + `shooting_guide.md`; pengguna menyetujui lalu merekam. **Jalur B:** pengguna merekam tanpa naskah; Claude mengaudit transkrip (4 tahap) setelah handoff.
2. Taruh rekaman (nama file bebas) di `proyek/<slug>/`, lalu jalankan `1_siapkan.bat <slug>`. Laptop menjalankan auto-discovery, menormalkan video ke 1080×1920/30 fps (timeline asli dipertahankan), memverifikasi sinkronisasi audio enhanced, menulis `MEDIA_REPORT.json`, dan membuat contact sheet.
3. Siapkan audio bersih dengan alat eksternal serta `.srt`/`.words.json` pada timeline video asli. Jalankan `1b_buat_handoff.bat <slug>` untuk `HMS_TO_CLAUDE.json`.
4. Kirim `HMS_TO_CLAUDE.json`, `.srt`, naskah/catatan audit, dan contact sheet kepada Claude (`.words.json` tetap di laptop). Claude mengembalikan satu `scene_plan.json` (version 5.6).
5. Letakkan `scene_plan.json` di folder proyek. Jalankan `2b_cek_rencana.bat <slug>`, lalu `2c_pratinjau.bat <slug>` untuk memeriksa visual, marker, subtitle, safe zone, dan `LAPORAN_KOMPOSISI.json`.
6. Setelah preview disetujui, jalankan `3_render.bat <slug>` atau `4_render_satu_klik.bat <slug>`. Laptop menangani Voice Marker, compositing, audio mix, matting opsional, subtitle, thumbnail, render final, dan QC.
7. Setelah QC, laptop menghasilkan `HMS_RENDER_HANDOFF.json/.md`. Jika status `PASS`, kirim handoff, naskah/catatan audit, subtitle final, dan `scene_plan.json` kepada Claude. Claude membuat `paket_publikasi.md`.

## Batas peran dan efisiensi

- Claude: editorial/narasi, keputusan visual, scene plan, thumbnail brief, publikasi.
- Laptop: auto-discovery media, verifikasi sinkronisasi audio, timestamp/Voice Marker, validasi, render, thumbnail rendering, QC, laporan teknis.
- Pengguna: merekam, menjalankan transkripsi, mendengarkan audio/preview, menyetujui, menerbitkan.
- Jangan kirim MP4 atau WAV ke Claude untuk pekerjaan rutin. Kirim contact sheet dan JSON handoff; kirim cuplikan hanya bila inspeksi visual spesifik dibutuhkan.
- Jangan minta Claude menghitung marker, durasi, LUFS, frame, atau QC yang sudah dilaporkan laptop.
- Jangan minta laptop menulis hook, caption, atau SEO copy.

## Profil ringan

- Encoder CPU menggunakan 2 thread; preset default fast/medium sesuai profil.
- `lapisan.mode_video: "asli"` pada adegan statis menghemat matting; `matting.enabled=false` mematikan semuanya (subjek diam, latar asli); jika aktif pilih `engine: "modnet"` (default), inferensi 576 px, 1/5 frame, edge feather 1.2. Fallback: `rembg` U²-NetP.
- Gunakan particle density 0.18–0.42; batasi MG/FX hingga 2–3 fokus per scene.
- Tutup browser/tab dan aplikasi berat. Sisakan ruang disk untuk frame intermediate dan MP4.
- Untuk preview tersendat, kurangi density, nonaktifkan matting, kurangi SVG kompleks, atau render scene panjang bertahap.

## Trade-off audio

Engine tidak melakukan denoise; kualitas audio bersih sepenuhnya berasal dari alat pembersih eksternal pengguna. Bila tidak ada audio enhanced terpisah, audio tertanam dari video dipakai sebagai fallback dengan high-pass ringan. Verifikasi sinkronisasi durasi lewat `AUDIO_SYNC_REPORT.json`.

## Trade-off render

Animasi GSAP dan Canvas diambil per output frame supaya tween tidak membeku. Mode A + matting dan adegan berbingkai membutuhkan dua capture browser pada frame tersebut; mode lain satu capture. Ini menjaga motion, tetapi memperlambat render dibanding compositor statis. Render 1080p penuh pada Core i3/8 GB tidak dijamin realtime dan harus diuji pada perangkat yang digunakan.

## Perintah utilitas

```bat
python engine\scripts\hms_cli.py doctor
python engine\scripts\hms_cli.py discover <slug>
python engine\scripts\hms_cli.py marker <slug>
python engine\scripts\hms_cli.py handoff <slug>
python engine\scripts\check_stage_js.py
node --check engine\assets\particles-engine.js
python engine\scripts\sfx_synth.py
```
