# Audio dan Subtitle — Batas Tugas (5.6)

## Laptop

- Auto-discovery memilih audio enhanced (nama bebas) dan file `.srt`/`.words.json`.
- Memverifikasi sinkronisasi durasi audio vs video (toleransi 1,5 frame) → `AUDIO_SYNC_REPORT.json`.
- Menjalankan Voice Marker, KEEP ranges, clean trim, loudness final, BGM sidechain ducking, SFX, dan sinkronisasi audio ke frame.
- Mengubah SRT menjadi ASS dengan highlight kata bila timestamp word-level tersedia.
- Mengekstrak `vo_source.wav` (lossless PCM 48 kHz) dari rekaman asli saat `1_siapkan`, sebagai bahan enhance eksternal. **Tidak** melakukan denoise internal.

## Keseimbangan SFX (5.6)

| Kunci `profil.json` → `audio` | Bawaan | Rentang | Fungsi |
| --- | --- | --- | --- |
| `volume_sfx` | 1.35 | 0–2 | volume keseluruhan SFX |
| `sfx_gain` | 0.45 | 0.1–1 | gain dasar |
| `sfx_puncak` | 0.5 | 0.2–0.95 | puncak tiap berkas disamakan (penguatan maks 4×) |
| `duck_sfx` | 0.25 | 0–0.8 | BGM diredam saat SFX berbunyi |
| `true_peak` | −1.5 | −9…−0.5 | batas akhir (soft-clip) |

VO tidak diredam oleh SFX. Bila SFX terasa keras pada materi reflektif, turunkan `volume` per SFX atau `volume_sfx`. `profil.json` lama yang menulis `volume_sfx` tetap dipakai apa adanya.

## Pengguna

- Menyiapkan audio bersih (enhanced) dengan alat pembersih mandiri.
- Menghasilkan `.srt` dan `.words.json` pada timeline video asli.
- Mendengarkan audio dan menyetujui sebelum render final.

## Claude

- Memakai transkrip untuk memahami isi, ritme, dan kebutuhan visual.
- Tidak menghitung timestamp Voice Marker, durasi frame, LUFS, atau offset secara manual.
- Meminta perbaikan transkrip hanya jika kesalahan kata berdampak pada makna/narasi.

Lihat `references/auto-discovery.md`, `voice-markers.md`, `audio-prep-local.md`, dan `audio-and-licensing.md`.
