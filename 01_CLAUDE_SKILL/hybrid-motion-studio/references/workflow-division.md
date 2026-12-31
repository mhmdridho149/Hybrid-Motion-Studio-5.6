# Workflow Division — Claude × Laptop × Producer (5.6)

## Prinsip desain

Keputusan kreatif dibuat satu kali oleh Claude; fakta media dan pemrosesan deterministik dihitung satu kali oleh laptop; keputusan persetujuan tetap pada pengguna. Sejak v5.4 media dideteksi otomatis (nama file bebas), audio disiapkan eksternal, dan tersedia dua jalur produksi (Planned & Spontaneous) di atas satu engine yang sama.

## Laptop = Final Render Executor

Engine **hanya**: auto-discovery media, verifikasi sinkronisasi, Voice Marker, trim/join, compositing sesuai `scene_plan`, mix audio, encode final, render thumbnail, QC, dan handoff faktual.

Engine **tidak** merancang adegan, komposisi, gerak, atau teks. Nilai yang ditulis Claude adalah kebenaran. Heuristik yang tersisa adalah fallback:

| Fallback | Hanya bila | Cara mengambil alih |
| --- | --- | --- |
| mode/partikel/`teks_anim`/`mode_video` | field kosong | tulis field-nya |
| penempatan ulang (anti-tabrakan) | elemen menimpa subjek/elemen lain atau keluar zona | beri ruang lewat `subjek.pos`, `rect`, `zona_teks` |
| SFX otomatis | adegan tanpa kunci `sfx` | tulis `sfx` (boleh `[]`) |
| latar asli | mask buruk atau matting tidak tersedia | pasang matting / hindari bagian sulit |

Penyesuaian dicatat di `LAPORAN_KOMPOSISI.json`; Claude memakainya untuk merevisi plan.

## Dua jalur

- **Jalur A — Planned:** ide → naskah → rekam → scene plan. Sumber kebenaran: naskah final.
- **Jalur B — Spontaneous:** rekam tanpa naskah → audit 4 tahap → scene plan. Sumber kebenaran: rekaman asli.

## Batas tanggung jawab

| Aktivitas                                             | Claude              | Laptop                   | Pengguna                        |
| ----------------------------------------------------- | ------------------- | ------------------------ | ------------------------------- |
| Riset, naskah, audit editorial / audit spontan        | Owner               | —                        | Approver                        |
| Shooting Guide (Jalur A)                              | Owner               | —                        | Recorder                        |
| Perekaman video                                       | —                   | —                        | Owner                           |
| Auto-discovery media + probe                          | Consume report      | Owner                    | —                               |
| Audio enhanced (denoise/enhance eksternal)            | —                   | —                        | Owner (alat audio)              |
| Ekstraksi audio, resample, loudness final, BGM/SFX    | Consume report      | Owner                    | Listen/approve                  |
| Transkripsi SRT/word-level                            | Consume             | Validasi timebase        | Jalankan alat audio/transkripsi |
| Voice Marker + KEEP ranges + retiming                 | Jangan hitung ulang | Owner                    | Review report bila warning      |
| Mode A/B/C, komposisi 5 layer, FX/MG, pace            | Owner               | Render exact IDs         | Approve preview                 |
| Gerak subjek, bingkai video, koordinat, tipografi     | Owner               | Eksekusi + laporan       | Approve preview                 |
| Thumbnail composition brief                           | Owner               | Render JPG               | Approve                         |
| MP4, subtitle, audio mix, matting, QC                 | Diagnose from logs  | Owner                    | Approve preview/final           |
| Metadata SEO, judul, caption, hashtag, pinned comment | Owner               | Report factual data only | Approve/publish                 |

## Tiga file komunikasi

1. **`HMS_TO_CLAUDE.json`** _(Laptop → Claude, pra-render)_ — hasil auto-discovery (file terpilih), metadata media, status audio enhanced dan verifikasi sinkronisasi, keberadaan SRT/word-level, hasil Voice Marker, dan daftar file yang perlu dilampirkan.
2. **`scene_plan.json`** _(Claude → Laptop)_ — instruksi komposisi, trimming, dan penyutradaraan. Semua timestamp pada **timeline video asli**.
3. **`HMS_RENDER_HANDOFF.json`** _(Laptop → Claude, pasca-QC)_ — metadata aktual FFprobe, status QC, subtitle final, thumbnail, lisensi.

## Catatan token

Claude hanya perlu menerima `HMS_TO_CLAUDE.json`, file `.srt`, dan contact sheet. `.words.json` diproses lokal untuk Voice Marker dan sinkron kata secara deterministik. Jangan kirim MP4/WAV untuk pekerjaan rutin.

## Prompt handoff singkat

### Minta Claude membuat scene plan

> Gunakan skill `hybrid-motion-studio`. Lampiran berisi `HMS_TO_CLAUDE.json`, naskah/SRT, dan contact sheet. Jalur A: audit naskah. Jalur B: lakukan 4 tahap audit spontan. Hasilkan satu `scene_plan.json` valid (version 5.6) dengan timestamp timeline asli, koordinat dan `zona_teks` eksplisit. Gunakan katalog lokal. Jangan hitung ulang Voice Marker, durasi, atau timestamp media.

### Minta Claude membuat paket publikasi

> Gunakan skill `hybrid-motion-studio`. Lampiran berisi `HMS_RENDER_HANDOFF.json`, naskah final, subtitle final, scene plan, dan catatan lisensi. Periksa `render.qc_status`; bila bukan `PASS`, jangan buat paket publikasi dan bantu diagnosis. Bila `PASS`, hasilkan satu `paket_publikasi.md` lengkap untuk platform yang ditetapkan skill, dengan copy jujur berdasarkan konten final.

Kedua prompt ini sengaja pendek. Jangan menempel ulang katalog efek, schema, atau panduan teknis yang sudah dimiliki skill.
