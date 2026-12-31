# Ringkasan Rilis — Production 5.4 (Auto-Discovery + Dual Creative Workflow)

Production 5.4 menyederhanakan jalur media dan membuka dua alur kreatif di atas satu engine. Lihat `WORKFLOW_AUDIT_5.4.md` untuk audit dan keputusan arsitektur; `AUDIT_PRODUCTION_v5.2.md` tetap sebagai catatan historis.

## Perubahan inti (v5.3 → v5.4)

- **Auto-discovery media:** penamaan file bebas; engine mendeteksi video/audio/`.srt`/`.words.json` dari FFprobe, base name, dan durasi. `hms_project.json` mengatasi ambiguitas. Tidak ada pemilihan acak.
- **Audio eksternal:** engine tidak lagi melakukan denoise atau membuat audio perantara (`audio_prep.py` dihapus). `audio_sync.py` memverifikasi sinkronisasi durasi → `AUDIO_SYNC_REPORT.json`.
- **Dual workflow:** Jalur A (Planned) dan Jalur B (Spontaneous) memakai engine, schema, dan renderer yang sama.
- **Timeline asli:** semua timestamp `scene_plan` mengacu ke timeline video asli; satu kali final encoding tanpa video perantara.
- **Pustaka kreatif diperluas:** transisi baru (`slide`/`iris`/`glitch`), FX baru, MG baru, dan partikel baru (lihat `hybrid-motion-studio/references/library-catalog.md`).

## Pembagian final

- **Claude:** riset/editorial/audit, naskah/Shooting Guide (Jalur A), audit spontan (Jalur B), komposisi kreatif, scene plan, thumbnail brief, dan paket publikasi setelah QC.
- **Laptop:** auto-discovery, verifikasi sinkronisasi, Voice Marker, validasi, render, mix, thumbnail, QC, dan handoff faktual.
- **Pengguna:** merekam, menyiapkan audio enhanced + transkripsi, menyetujui preview/final, menerbitkan.

## Struktur

- `02_LOCAL_RENDER_ENGINE/` — runtime Windows dan proyek lokal.
- `hybrid-motion-studio/` — Skill Claude mandiri.
- `WORKFLOW_AUDIT_5.4.md` — audit, pembagian kerja, dan batasan.
