> Rilis 5.6: lihat `../CHANGELOG.md` di akar paket.

# Changelog — Hybrid Motion Studio

## Production 5.4 — Auto-Discovery + Dual Creative Workflow

- Auto-discovery media (nama file bebas) melalui `media_discovery.py`: deteksi video/audio/`.srt`/`.words.json` dari FFprobe, base name, dan durasi; `hms_project.json` untuk override ambiguitas; perintah CLI `discover`.
- Menghapus denoise internal dan audio perantara (`audio_prep.py` dihapus). Audio bersih disiapkan eksternal; `audio_sync.py` hanya memverifikasi sinkronisasi → `AUDIO_SYNC_REPORT.json`.
- `1_siapkan` otomatis mengekstrak `vo_source.wav` (lossless PCM 48 kHz stereo) dari rekaman asli untuk di-enhance eksternal; `vo_source`/`vo_clean` direservasi agar tidak dianggap kandidat audio enhanced.
- Dukungan Dual Workflow (Jalur A Planned & Jalur B Spontaneous) di atas satu engine, schema, dan renderer.
- Matting **aktif default** dengan engine **MODNet ONNX** (`matting.engine: "modnet"`); fallback `rembg` U²-NetP / MediaPipe / RVM. Model via `0c_unduh_model_matting.bat` (URL konfigurabel).
- Voice Marker: perintah baru **`skill selesai`/`berhenti`/…** (tandai akhir video, buang 5 detik sebelum kata hingga akhir) + alias lebih banyak untuk mulai/potong/hapus.
- Kontrak `scene_plan` v5.4 (kompatibel 5.2/5.3): transisi `slide`/`iris`/`glitch`; FX `FX_ZOOM_BREATHE`/`FX_PARALLAX_TILT`/`FX_SHAKE_SOFT`/`FX_RGB_SPLIT`/`FX_VIGNETTE_PULSE`; MG `MG_TICKER`/`MG_QUOTE_CARD`/`MG_BEFORE_AFTER`/`MG_CHECKLIST`/`MG_ARROW_FLOW`/`MG_COUNTDOWN`/`MG_CTA_BUTTON`/`MG_TIMELINE_STRIP`/`MG_KEYWORD_PILL`; partikel `sakura-petals`/`starfield`/`ember-glow`/`tech-grid`/`snow-soft`.
- Handoff diperbarui ke `HMS_TO_CLAUDE/2.0` dan `HMS_RENDER_HANDOFF/2.0`, memuat blok `discovery`.
- Timeline acuan video asli dipertahankan; satu kali final encoding tanpa video perantara.

## Production 5.2 — 28 Desember 2026

- 5-layer Z-Space compositing dengan Far BG, Midground, Props/UI, Foreground Subject, dan Top Overlay.
- Mode A/B/C dan visual micro-reset sekitar 3 detik; GSAP/Canvas diambil per frame agar tween tidak membeku.
- Subject matting U²-NetP `rembg` CPU opsional, resolusi kerja terbatas, sparse inference, temporal blend, edge feather, rim light, dan fallback tanpa matting.
- Lima preset partikel kontekstual dan background tematik prosedural.
- Pustaka FX/MG/ikon/prop parametrik; manifest JSON sebagai format kerja utama.
- Ikon HMS orisinal offline berlisensi MIT; utilitas sinkronisasi ikon Tabler upstream secara opsional.
- 11 SFX prosedural orisinal; katalog BGM berlisensi yang memerlukan verifikasi manual; FFmpeg sidechain auto-ducking.
- Kinetic subtitle dengan timing word-level, safe zone, Voice Marker, clean trim, dan penjagaan frame/timebase.
- Smart thumbnail 1280×720 dan `paket_publikasi.md` lintas platform.
- Skill Claude dan mesin laptop memakai validator serta contoh `scene_plan` release 5.2 yang sama.
- Installer Windows Python 3.13 dengan dependensi dasar ringan; matting dipisahkan sebagai instalasi opsional.

## Riwayat sebelum 5.2

Lihat `02_LOCAL_RENDER_ENGINE/CHANGELOG.md` untuk migrasi lokal, Voice Marker, dan pembaruan sebelumnya.

## Production 5.3 — Balanced Workflow

- Clear role split: Claude owns scripts, visual creative direction and publication; laptop owns media/audio processing, timebase, rendering and QC.
- Added local audio extraction and conservative FFmpeg denoise (`vo_source.wav`, `vo_clean.wav`, `AUDIO_PREP_REPORT.json`).
- Added compact pre-render and post-render handoffs (`HMS_TO_CLAUDE.*`, `HMS_RENDER_HANDOFF.*`).
- Removed the generic local publication generator; Claude is the single publisher.
- Removed duplicate MP3 extraction during ingest; transcription now uses the single 48 kHz `vo_clean.wav` track.
- Moved post-render handoff generation to after QC and included actual FFprobe metadata plus QC status.
- Added operator warning when a preserved clean-voice file cannot be tied to the current video fingerprint.
- Fixed contact-sheet JPEG export pixel format for newer FFmpeg builds.
- Aligned thumbnail schema and renderer for `layout` left/center/bottom and explicit `text_side` left/right/auto.
- Added an explicit preview approval prompt before one-click final render.
- Added one-click handoff launcher and concise workflow references.
- Preserved scene plan schema 5.2 for backwards compatibility.
