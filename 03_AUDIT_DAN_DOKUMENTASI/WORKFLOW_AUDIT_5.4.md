# Workflow Audit & Upgrade — Production 5.4

Audit menyeluruh terhadap skill `hybrid-motion-studio` dan mesin `02_LOCAL_RENDER_ENGINE`
berdasarkan `spesifikasi_upgrade_hybrid_motion_studio_v5_4.md`.

## 1. Audit baseline (v5.3) — temuan

1. **Penamaan file kaku.** `hms_cli`, `handoff_engine`, `render_job`, dan `audio_engine`
   mencari nama baku (`raw.mp4`, `<slug>_siap.mp4`, `vo_clean.wav`, `sub.srt`).
2. **Proses audio internal.** `audio_prep.py` melakukan denoise FFmpeg (`afftdn`) dan
   membuat audio perantara (`vo_source.wav`, `vo_clean.wav`) + `AUDIO_PREP_REPORT.json`.
   Spesifikasi v5.4 menghapus ini (audio disiapkan eksternal).
3. **Alur tunggal.** Hanya jalur Planned Production; belum ada jalur Spontaneous.
4. **Handoff dokumentasi.** Referensi menyebut "dua artefak handoff" padahal ada tiga
   file; tidak ada berkas override ambiguitas media.
5. **Pustaka kreatif terbatas.** 6 FX, 13 MG, 5 partikel, 4 transisi.
6. **Duplikasi skema/script.** `scene_plan.schema.json`, `rencana.py`, `visual_director.py`
   ada di folder engine dan skill (harus disinkronkan); `konfig.py` skill tertinggal
   (punya/tidak punya kunci `prep_*`).

## 2. Perubahan v5.4

- **Auto-Discovery** (`engine/scripts/media_discovery.py`): deteksi video/audio/`.srt`/
  `.words.json` dari FFprobe, base name, durasi, dan petunjuk nama; ambiguitas → berhenti
  dan meminta `hms_project.json`; perintah CLI `discover`.
- **Audio eksternal:** `audio_prep.py` dihapus; `engine/scripts/audio_sync.py` hanya
  memverifikasi sinkronisasi durasi → `AUDIO_SYNC_REPORT.json`. `konfig.py` engine
  kehilangan kunci `prep_mode`/`prep_noise_reduction_db`.
- **Dual workflow:** SKILL.md + `references/audit-spontan.md` menambahkan Jalur A/B.
- **Handoff:** `HMS_TO_CLAUDE/2.0` dan `HMS_RENDER_HANDOFF/2.0` dengan blok `discovery`.
- **Pustaka kreatif diperluas:** transisi `slide`/`iris`/`glitch`; FX `FX_ZOOM_BREATHE`/
  `FX_PARALLAX_TILT`/`FX_SHAKE_SOFT`/`FX_RGB_SPLIT`/`FX_VIGNETTE_PULSE`; MG `MG_TICKER`/
  `MG_QUOTE_CARD`/`MG_BEFORE_AFTER`/`MG_CHECKLIST`/`MG_ARROW_FLOW`/`MG_COUNTDOWN`/
  `MG_CTA_BUTTON`/`MG_TIMELINE_STRIP`/`MG_KEYWORD_PILL`; partikel `sakura-petals`/
  `starfield`/`ember-glow`/`tech-grid`/`snow-soft`. Diterapkan di `stage_template.html`,
  `particles-engine.js`, dan `web_renderer.py` (kompositor RGB-split + vignette pulse).
- **Kontrak scene_plan v5.4** (kompatibel 5.2/5.3): enum diperluas dan `version` menerima
  `"5.2"|"5.3"|"5.4"`.
- **Ekstraksi audio sumber:** `1_siapkan` otomatis mengekstrak `vo_source.wav` (lossless
  PCM 48 kHz stereo) dari rekaman **asli** untuk memudahkan enhance eksternal; dicatat di
  `MEDIA_REPORT.json` → `source_audio`. Nama `vo_source`/`vo_clean` direservasi agar tidak
  dianggap kandidat audio enhanced.

## 3. Pembagian tugas (v5.4)

| Komponen / Pemilik     | Tanggung jawab utama                                                                                                                                                                                 |
| :--------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **User**               | Perekaman video & persetujuan preview.                                                                                                                                                               |
| **Alat Audio Mandiri** | Denoise/enhance, pembuatan `.srt`, dan `.words.json`.                                                                                                                                                |
| **Laptop (Engine)**    | Auto-discovery, FFprobe, Voice Marker, pemotongan/penggabungan, compositing subtitle/FX/MG, mixing audio (volume, sample rate, limiter, BGM/SFX — tanpa denoise ulang), final render, thumbnail, QC. |
| **Claude (Director)**  | Ide/naskah/Shooting Guide (Jalur A), audit konten spontan (Jalur B), konsep visual, pemilihan aset FX/MG/ikon/partikel, `scene_plan.json`, konsep thumbnail, paket publikasi.                        |

## 4. File yang berubah

**Engine (`02_LOCAL_RENDER_ENGINE/`):** `media_discovery.py` (baru), `audio_sync.py` (baru),
`audio_prep.py` (dihapus), `hms_cli.py`, `handoff_engine.py`, `render_job.py`,
`audio_engine.py`, `konfig.py`, `rencana.py`, `visual_director.py`, `scene_plan.schema.json`,
`scene_plan.contoh.json`, `stage_template.html`, `assets/particles-engine.js`,
`web_renderer.py`; dokumen `README.md`, `CHANGELOG.md`, `PANDUAN_LAPTOP.md`, `0_pasang.bat`,
`contoh/profil.contoh.json`.

**Skill (`hybrid-motion-studio/`):** `SKILL.md`, `README.md`, `scripts/scene_plan.schema.json`,
`scripts/rencana.py`, `scripts/visual_director.py`, `scripts/scene_plan.contoh.json`,
`contoh/scene_plan.contoh.json`; referensi `auto-discovery.md` (baru), `audit-spontan.md` (baru),
`workflow-division.md`, `production-pipeline.md`, `windows-local-render.md`,
`audio-prep-local.md`, `subtitle-audio.md`, `voice-markers.md`, `qc-pemulihan.md`,
`subtitle-thumbnail-publishing.md`, `narasi.md`, `library-catalog.md`, `asset-library.md`,
`adegan-gerak.md`, `particles-and-director.md`.

**Root:** `README.md`, `CHANGELOG.md`, `RINGKASAN_PEMBARUAN.md`, `WORKFLOW_AUDIT_5.4.md` (baru).

## 5. Cara memverifikasi

```bat
python -m compileall -q 02_LOCAL_RENDER_ENGINE\engine\scripts
python 02_LOCAL_RENDER_ENGINE\engine\scripts\check_stage_js.py
node --check 02_LOCAL_RENDER_ENGINE\engine\assets\particles-engine.js
python 02_LOCAL_RENDER_ENGINE\engine\scripts\hms_cli.py discover <slug>
python 02_LOCAL_RENDER_ENGINE\engine\scripts\hms_cli.py doctor
```

Validator scene plan: `python 02_LOCAL_RENDER_ENGINE\engine\scripts\cek_plan.py scene_plan.json`.

## 6. Penerimaan dan batasan

- Kontrak scene_plan tetap kompatibel mundur: proyek lama (`raw.mp4`/`vo_clean.wav`/`sub.srt`)
  tetap terdeteksi karena auto-discovery mengenali file apa pun dengan stream yang sesuai.
- Auto-discovery menolak memilih acak; ketiadaannya pada folder memunculkan pesan perbaikan.
- Denoise dan pembuatan audio perantara dihapus dari engine; kualitas audio bergantung pada
  alat eksternal pengguna.
- Render end-to-end pada Windows Core i3/8 GB belum dijalankan di lingkungan audit ini;
  sintaks Python/JS, skema JSON, dan validasi scene_plan sudah diverifikasi.
