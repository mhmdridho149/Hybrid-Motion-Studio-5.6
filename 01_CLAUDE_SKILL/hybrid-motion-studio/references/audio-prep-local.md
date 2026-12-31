# External Audio Preparation (v5.4)

Sejak v5.4 engine **tidak** melakukan denoise atau membuat audio perantara internal.
Audio bersih (enhanced) disiapkan **eksternal** oleh pengguna dengan alat pembersih
mandiri, lalu diletakkan di folder proyek dengan nama bebas.

## Yang dilakukan pengguna (alat audio mandiri)

- Rekam video.
- Bersihkan audio (denoise/enhance), tanpa memotong silence atau mengubah speed diam-diam.
- Hasilkan: enhanced audio (`.wav`/`.m4a`/…), `.srt`, dan `.words.json`.
- Pastikan semuanya berada pada **timeline video asli** (durasi video sama).

## Yang dilakukan engine (laptop)

- Mengekstrak `vo_source.wav` (lossless PCM 48 kHz stereo) dari rekaman **asli** saat `1_siapkan`, sebagai bahan untuk di-enhance eksternal.
- Auto-discovery menemukan audio enhanced (prioritas penanda `enhanced/clean/vo`).
- `audio_sync.py` memverifikasi durasi audio vs video (toleransi 1,5 frame) → `AUDIO_SYNC_REPORT.json`.
- Mixing akhir: trim Voice Marker, loudness normalisation, limiter/true-peak, BGM sidechain ducking, dan penempatan SFX. **Tanpa denoise ulang.**
- Bila tidak ada audio enhanced, engine memakai audio tertanam dari video sebagai fallback (dengan high-pass ringan).

## Batas teknik

- Engine tidak melakukan source separation AI. Kualitas bersih sepenuhnya berasal dari alat eksternal pengguna.
- Tidak ada time-stretch pada tahap render; audio harus sudah sejalan dengan video.
- Bila durasi audio dan video berbeda, engine memperingatkan dan Anda harus memperbaiki sumber sebelum render.

Lihat juga `references/auto-discovery.md`, `references/subtitle-audio.md`, dan `references/audio-and-licensing.md`.
