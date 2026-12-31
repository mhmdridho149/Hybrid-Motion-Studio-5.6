# Changelog — Hybrid Motion Studio 5.6

## 5.6 — Directed composition

Lihat `../CHANGELOG.md` untuk daftar lengkap dan `../ENGINE_DELTA_5.6.md` untuk rincian per berkas.

## 5.5 — Render reliability + modular packaging

- Perbaiki cleanup Chromium dan decoder FFmpeg agar tetap berjalan saat render/JS error.
- Simpan diagnostik stderr FFmpeg ke `proyek/<slug>/ffmpeg.stderr.log`.
- Validasi MP4 sementara dengan FFprobe dan cek durasi sebelum dipromosikan sebagai hasil final.
- Promosikan hasil melalui staging file pada direktori tujuan; hasil final lama tidak diganti jika render/validasi/copy gagal.
- Hentikan render saat auto-discovery audio ambigu; jangan diam-diam memakai audio kamera sebagai fallback.
- Jadikan `doctor` fail-fast untuk versi Python, FFmpeg/FFprobe, modul inti, filter wajib, dan Chromium.
- Samakan versi Python instalasi dengan baseline Python 3.13.
- Pisahkan direktori Claude Skill, local render engine, dan audit; hilangkan `.venv`, bytecode, dan cache dari paket distribusi.
- Kontrak `scene_plan` tetap v5.4 untuk kompatibilitas.

# Changelog — Hybrid Motion Studio

## Production 5.5 — Auto-Discovery + Dual Creative Workflow

- Auto-discovery media (nama file bebas) melalui `media_discovery.py`: deteksi video/audio/`.srt`/`.words.json` dari FFprobe, base name, dan durasi. `hms_project.json` untuk override ambiguitas; perintah `discover`.
- Menghapus denoise internal dan audio perantara (`audio_prep.py` dihapus). Audio bersih disiapkan eksternal; `audio_sync.py` hanya memverifikasi sinkronisasi → `AUDIO_SYNC_REPORT.json`.
- `1_siapkan` otomatis mengekstrak `vo_source.wav` (lossless PCM 48 kHz stereo) dari rekaman **asli** untuk di-enhance eksternal; dicatat di `MEDIA_REPORT.json` (`source_audio`). `vo_source`/`vo_clean` direservasi agar tidak dianggap kandidat audio enhanced saat auto-discovery.
- Dukungan Dual Workflow (Jalur A Planned & Jalur B Spontaneous) di atas satu engine, schema, dan renderer.
- Matting kini **aktif default** (`matting.enabled: true`) dengan engine **MODNet ONNX** (`matting.engine: "modnet"`) — lebih ringan + tepi rambut lebih halus dari U²-NetP; fallback otomatis `rembg` U²-NetP → MediaPipe → RVM → A-roll tanpa cutout. Model `modnet.onnx` diunduh via `0c_unduh_model_matting.bat` (URL: env `HMS_MODNET_URL` / `engine/assets/models/matting_url.txt`); runtime `onnxruntime` (CPU).
- Voice Marker diperkaya: perintah baru **`skill selesai`** (+ `berhenti`/`habis`/`tutup`/`stop`/`finish`/`end`/`done`/`kelar`) menandai akhir video dan membuang 5 detik sebelum kata hingga akhir; alias tambahan untuk mulai (`rekam`/`rec`/`record`/`ambil`/`take`/`action`/`aksi`), potong (`cukup`), dan hapus (`batal`/`cancel`/`buang`/`ulang`/`retake`/`redo`/`reset`).
- Kontrak `scene_plan` v5.4 (kompatibel 5.2/5.3): transisi baru `slide`/`iris`/`glitch`; FX `FX_ZOOM_BREATHE`/`FX_PARALLAX_TILT`/`FX_SHAKE_SOFT`/`FX_RGB_SPLIT`/`FX_VIGNETTE_PULSE`; MG `MG_TICKER`/`MG_QUOTE_CARD`/`MG_BEFORE_AFTER`/`MG_CHECKLIST`/`MG_ARROW_FLOW`/`MG_COUNTDOWN`/`MG_CTA_BUTTON`/`MG_TIMELINE_STRIP`/`MG_KEYWORD_PILL`; partikel `sakura-petals`/`starfield`/`ember-glow`/`tech-grid`/`snow-soft`.
- Handoff diperbarui ke `HMS_TO_CLAUDE/2.0` dan `HMS_RENDER_HANDOFF/2.0` dengan blok `discovery`.
- Timeline acuan video asli dipertahankan; satu kali final encoding tanpa video perantara.

## Production 5.3 — Balanced Workflow

- Pemisahan peran: Claude = naskah/penyutradaraan/publikasi; laptop = media/audio/timestamp/render/QC.
- Handoff ringkas pra-render (`HMS_TO_CLAUDE`) dan pasca-QC (`HMS_RENDER_HANDOFF`); hapus generator publikasi generik di laptop.
- Peringatan konsistensi saat audio bersih yang dipertahankan tidak dapat dikaitkan dengan fingerprint video.
- Prompt handoff singkat dan referensi workflow yang lebih rapi. (Digantikan alur audio oleh 5.4.)

## Production 5.2

- Standarkan scene plan release 5.2, five-layer Z-Space, mode visual A/B/C dan visual micro-reset sekitar 3 detik.
- Tambah matting lokal rembg U²-NetP CPU yang opsional, resolusi inferensi adaptif, sparse frame sampling, edge feather, rim light dan A-roll fallback.
- Sinkronkan stage capture dengan GSAP/Canvas setiap frame agar animasi tidak membeku; dua pass hanya untuk Mode A saat matting aktif.
- Tambah particle engine kontekstual lima preset dan auto-director berbasis tema/kata kunci.
- Perluas FX/MG parametrik termasuk glass card, phone mockup, progress, highlight dan icon prop.
- Perkuat mixer dengan FFmpeg sidechaincompress/fallback envelope dan penguncian audio ke 1600 sampel per frame 30 fps.
- Tambah generator SFX prosedural CC0, BGM katalog dengan metadata/sidecar lisensi, dan mood folder.
- Tambah kinetic word subtitle, clean trim, smart thumbnail dan auto `paket_publikasi.md` multiplatform.
- Pisahkan dependency matting dari installer dasar, tambahkan virtual environment Windows, QA JS dan dokumentasi Python 3.13.

## Voice Marker

- Deteksi `skill/skil mulai|start`, `potong|cut|jeda`, `hapus` dengan margin lima detik, 30 fps inward rounding, state machine take, subtitle retiming dan laporan.

## Blueprint foundation

- Render lokal tanpa Kaggle, audio swap `vo_clean.wav`, custom SVG + GSAP, FX/MG library, preview 540×960, final 1080×1920 dan QC.
