# Hybrid Motion Studio — Production 5.6 (Final Render Executor, Windows)

**Target:** Windows 10/11 64-bit, Python 3.13, Intel Core i3/RAM 8 GB, FFmpeg/FFprobe dan Playwright Chromium. Node.js hanya untuk QA. Render berjalan lokal; tidak memakai Remotion atau Kaggle. Sejak 5.4 penamaan file **bebas** (auto-discovery) dan audio bersih disiapkan **eksternal**.

## 1. Instalasi satu kali

1. Pasang Python 3.13 64-bit dan FFmpeg lengkap; `ffmpeg` dan `ffprobe` harus tersedia pada PATH.
2. Ekstrak paket ke jalur pendek, misalnya `C:\HybridMotionStudio`.
3. Jalankan `0_pasang.bat` untuk membuat `.venv`, memasang dependensi dasar, Chromium, dan aset prosedural.
4. Matting (cut-out subjek) aktif secara **default** dengan engine **MODNet ONNX**: jalankan `0b_pasang_matting.bat`, lalu sediakan model dengan `0c_unduh_model_matting.bat` (URL via env `HMS_MODNET_URL` atau `engine/assets/models/matting_url.txt`). Fallback otomatis: rembg U²-NetP → MediaPipe → RVM → A-roll tanpa cutout. Untuk mematikan, set `"matting": {"enabled": false}` di `scene_plan.json`.

## 2. Diagnostik wajib sebelum render\n\nSetelah instalasi, jalankan `doctor.bat`. Pastikan Python 3.13, FFmpeg/FFprobe, modul Python inti, filter FFmpeg `subtitles`/`loudnorm`, dan Chromium Playwright berstatus OK. Jangan lanjut jika ada item wajib MISSING.\n\n## 3. Struktur proyek (nama file bebas)

Satu rekaman = satu folder `proyek\<slug>\`. Penamaan file bebas; engine mendeteksi peran file dari isi (FFprobe), base name, dan durasi.

```text
proyek/<slug>/
  <rekaman>.mp4            # video asli
  vo_source.wav            # OTOMATIS dari 1_siapkan: audio sumber lossless 48 kHz PCM untuk di-enhance
  <audio-enhanced>.wav     # audio bersih (alat pembersih eksternal, nama bebas)
  <transkrip>.srt          # subtitle valid (timeline video asli)
  <transkrip>.words.json   # word-level timestamp (opsional, disarankan)
  hms_project.json         # OPSIONAL: override bila ada ambiguitas
  naskah_final.md          # dari Claude (Jalur A) atau catatan_audit.md (Jalur B)
  scene_plan.json          # dari Claude
  profil.json              # opsional
  output/                  # hasil render, QC, thumbnail
```

Bila ditemukan lebih dari satu kandidat video/audio/`.srt` yang sah, engine berhenti dan meminta `hms_project.json`:

```json
{"video": "IMG_4821.mp4", "enhanced_audio": "hasil-enhanced.wav", "transcript": "transkrip-final.srt", "words": "transkrip-final.words.json"}
```

## 4. Pembagian kerja

- **Claude:** naskah/Shooting Guide → keputusan kreatif → `scene_plan.json` → `paket_publikasi.md`.
- **Laptop (Final Render Executor):** auto-discovery → verifikasi sinkronisasi → Voice Marker + timestamp → validasi → preview/final render → thumbnail render → QC dan handoff teknis. Laptop tidak merancang adegan, gerak, atau teks.
- **Pengguna:** rekam, siapkan audio enhanced + transkrip lewat alat mandiri, tinjau preview dan final.

Laptop tidak membuat copy publikasi generik. `paket_publikasi.md` hanya dibuat Claude setelah QC berstatus PASS.

## 5. Alur kerja per proyek

### A. Auto-discovery dan audio eksternal

```bat
1_siapkan.bat <slug>
```

Output utama: `<slug>_siap.mp4` (1080×1920/30 fps, timeline asli dipertahankan), **`vo_source.wav`** (audio sumber lossless 48 kHz PCM yang diekstrak otomatis dari rekaman **asli**), `AUDIO_SYNC_REPORT.json`, `MEDIA_REPORT.json`, dan contact sheet.

**Alur audio:** `1_siapkan` otomatis mengekstrak `vo_source.wav` dari rekaman asli (bukan dari `<slug>_siap.mp4`, agar tidak lewat encode lossy). Bawa `vo_source.wav` ke alat pembersih/enhance mandiri, lalu taruh hasilnya kembali di folder proyek dengan nama bebas (disarankan memuat penanda `enhanced`/`clean`). Engine **tidak** melakukan denoise internal; `audio_sync.py` hanya memverifikasi sinkronisasi durasi (toleransi 1,5 frame). `vo_source.wav` tidak akan pernah dianggap sebagai audio enhanced. Lihat hasil deteksi:

```bat
python engine\scripts\hms_cli.py discover <slug>
```

### B. Handoff kreatif

Siapkan `.srt` (dan `.words.json` bila ada) dari alat audio/transkripsi pada timeline video asli, lalu jalankan:

```bat
1b_buat_handoff.bat <slug>
```

Lampirkan `HMS_TO_CLAUDE.json`, `.srt`, naskah/catatan audit, dan contact sheet kepada Claude (`.words.json` tetap di laptop). Claude mengembalikan `scene_plan.json` (version 5.6; rencana 5.4 lama tetap bisa dirender).

### C. Render lokal

Salin `scene_plan.json` ke folder proyek, lalu jalankan:

```bat
2b_cek_rencana.bat <slug>
2c_pratinjau.bat <slug>
3_render.bat <slug>
```

Atau `4_render_satu_klik.bat <slug>`: launcher ini membuka preview dan menunggu persetujuan pengguna sebelum render final. Preview 540×960; final 1080×1920/30 fps.

Laptop menangani Voice Marker, trim frame-locked, retiming subtitle, audio mix/normalisation, BGM sidechain ducking, SFX, optional matting, Z-Space compositing, kinetic subtitles, thumbnail JPG, QC, dan `HMS_RENDER_HANDOFF.json`.

### D. Publikasi oleh Claude

Setelah render sukses, lampirkan `HMS_RENDER_HANDOFF.json`, naskah/catatan audit, SRT final (`sub_final.srt` bila marker aktif), dan `scene_plan.json` ke Claude. Claude membuat `paket_publikasi.md` untuk YouTube Shorts/Long, Facebook Reels, Instagram Reels, dan TikTok. Simpan file tersebut ke folder output. Semua copy perlu persetujuan pengguna.

### E. Fitur 5.6 di laptop

- `2b_cek_rencana.bat` mencetak perkiraan penempatan ulang teks; pratinjau menulis `LAPORAN_KOMPOSISI.json`. Kirim berkas itu ke Claude bila berisi PERINGATAN.
- Subjek bergerak dan anti-tabrakan yang akurat butuh matting (`0b_pasang_matting.bat`). Tanpa matting: subjek diam, latar asli, posisi subjek hanya diperkirakan.
- SFX lebih keras dari 5.5. Bila `profil.json` proyek Anda menulis `volume_sfx` sendiri, nilai itu tetap dipakai; ganti ke 1.35 untuk keseimbangan baru.
- SFX baru (`riser_soft`, `whoosh_deep`, `chime_rise`) sudah disertakan sebagai berkas WAV.

## 6. Perintah penting

```bat
.venv\Scripts\python engine\scripts\hms_cli.py doctor
.venv\Scripts\python engine\scripts\hms_cli.py discover <slug>
.venv\Scripts\python engine\scripts\hms_cli.py handoff <slug>
.venv\Scripts\python engine\scripts\hms_cli.py marker <slug>
.venv\Scripts\python engine\scripts\check_stage_js.py
node --check engine\assets\particles-engine.js
```

## 7. Batas resource dan audio

Untuk Core i3/RAM 8 GB: partikel rendah dan 1–3 komponen utama per scene. Cut-out subjek aktif default; nonaktifkan (`matting.enabled=false`) pada klip yang tidak butuh cutout karena Mode A + matting memperlambat render. Uji klip 10–30 detik sebelum render panjang.

Engine tidak melakukan denoise; kualitas audio bersih berasal dari alat eksternal. Bila durasi audio enhanced dan video berbeda, perbaiki sumber sebelum render. Mixing akhir menangani trim Voice Marker, loudness final, ducking BGM, SFX, dan pembatasan peak.
