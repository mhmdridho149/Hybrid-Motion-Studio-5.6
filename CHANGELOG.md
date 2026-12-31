# Changelog

## 5.6 — Komposisi terarah

### Ditambah
- Koordinat eksplisit (`subjek_pos`, `zona_teks`, `clearance`), lapisan L1–L5, anti-tabrakan.
- Subjek dinamis (`subjek`) dan FX `SLIDE`, `ZOOM_POP`, `GLOW_RIM`.
- Komposisi `video_frame`, `bingkai_video`, `MG_FRAME_CHROME`, `FX_FRAME_FLOAT`.
- Kinetic typography (`teks_anim`) dan 5 MG teks.
- Transisi `liquid`, `morph`, `zoom_blur`, `slide_up`, `dissolve_soft`.
- SFX `riser_soft`, `whoosh_deep`, `chime_rise`.
- Thumbnail `berlapis` dan `bingkai`; `LAPORAN_KOMPOSISI.json`; 17 tes.
- Referensi skill: komposisi-grid, subjek-dinamis, kinetic-typography, transisi-adaptif, video-frame.

### Diubah
- Engine ditegaskan sebagai Final Render Executor; auto-director hanya fallback.
- `volume_sfx` default 1.35; normalisasi SFX dan ducking BGM.

### Diperbaiki
- Param daftar MG ditolak validator.
- Pratinjau lewat `.bat` tidak memakai matting; `cek` tidak memeriksa tata letak.
- `ffmpeg.stderr.log` hilang; promosi hasil tidak atomik.
- `--matte` diabaikan; `modnet` tanpa cadangan.
- Label versi tidak seragam; `.words.json` ikut dilampirkan ke Claude.
