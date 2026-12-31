# Auto-Discovery Media (v5.4)

Sejak v5.4 penamaan file **tidak kaku**. Satu rekaman = satu folder proyek; engine
mendeteksi peran tiap file dari isi (FFprobe), base name, dan kecocokan durasi.

## Struktur folder

```text
proyek/<slug>/
├── <rekaman>.mp4                # video asli
├── vo_source.wav                # OTOMATIS dari 1_siapkan: audio sumber lossless untuk di-enhance
├── <audio-enhanced>.wav         # audio bersih dari alat pembersih eksternal
├── <transkrip>.srt              # subtitle valid (timeline video asli)
├── <transkrip>.words.json       # word-level timestamp (opsional, disarankan)
├── hms_project.json             # OPSIONAL: override bila ada ambiguitas
├── scene_plan.json              # output penyutradaraan (dari Claude)
└── output/                      # hasil render, QC, thumbnail
```

## Cara kerja

1. Engine memindai file (selain nama mesin: `scene_plan`, `profil`, `hasil_*`, dst.).
2. File dengan stream video → kandidat **video**; file audio → kandidat **audio enhanced**;
   `.srt` → **transkrip**; `*.words.json` → sidecar word-level.
3. Audio dengan penanda `enhanced/clean/vo/voice/vokal/suara/bersih` diprioritaskan;
   file dengan penanda `bgm/music/musik` diturunkan.
4. `*.words.json` dipasangkan ke `.srt` dengan base name yang sama.
5. Durasi audio enhanced dibandingkan dengan video (toleransi 1,5 frame). Bila berbeda,
   engine memperingatkan bahwa timeline tidak identik.

Lihat hasil deteksi:

```bat
python engine\scripts\hms_cli.py discover <slug>
```

Atau otomatis saat `1_siapkan.bat <slug>`.

## Aturan ambiguitas (tidak boleh memilih acak)

Jika ditemukan **lebih dari satu** kandidat yang sah untuk video, audio, atau `.srt`,
engine berhenti dan meminta keputusan. Tulis `hms_project.json`:

```json
{
  "video": "IMG_4821.mp4",
  "enhanced_audio": "hasil-enhanced.wav",
  "transcript": "transkrip-final.srt",
  "words": "transkrip-final.words.json"
}
```

Semua kunci opsional; isi hanya yang ambigu. Setelah itu jalankan ulang.

## Audio eksternal (tanpa denoise internal)

Engine **tidak** melakukan denoise atau membuat audio perantara internal. Saat `1_siapkan`, engine mengekstrak `vo_source.wav` (lossless PCM 48 kHz stereo) dari rekaman **asli** sebagai bahan yang bisa Anda bawa ke alat enhanced mandiri. Bawa hasil enhanced kembali ke folder proyek dengan nama bebas; engine hanya memverifikasi sinkronisasi (`AUDIO_SYNC_REPORT.json`) dan melakukan mixing akhir (loudness, limiter, BGM sidechain, SFX). Bila tidak ada audio enhanced terpisah, engine memakai audio tertanam dari video sebagai fallback.

Nama mesin `vo_source`/`vo_clean` tidak pernah dianggap kandidat audio enhanced, sehingga `vo_source.wav` aman berada di folder yang sama dengan file enhanced Anda.

## Hierarki sumber waktu

- `.words.json` — acuan presisi Voice Marker.
- `.srt` — acuan teks & pembagian visual.
- FFprobe — acuan mutlak durasi & metadata stream.

Semuanya mengacu pada **timeline video asli** (tanpa trim/speed tersembunyi).
