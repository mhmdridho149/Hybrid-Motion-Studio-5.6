# 5-Layer Z-Space dan 2.5D Modes

## Layer order

| Layer | Isi | z | Aturan |
| --- | --- | --- | --- |
| L1 — Far BG | latar prosedural (`matting.background`) | – | tidak mengalahkan subjek |
| L2 — Midground motion | `lapisan.latar_gerak`, headline raksasa | 10 (`#behind`) | di belakang cutout hanya bila matting aktif |
| L3 — Props 2.5D/UI | kartu, mockup, data, `mg_belakang`, `karakter_25d` | 10 / 60 | maks 2–3 fokus per adegan |
| L4 — Subjek | cutout A-roll, rim/glow, transform keyframe | 40 (kompositor) | identitas dan ekspresi tidak diubah |
| L5 — Foreground MG + teks | `mg`, `mg_depan`, kartu, judul | 60 (`#front`) | tidak menutupi subjek (anti-tabrakan) |
| Top | partikel, lalu vignette, grain, subtitle ASS | 90 (`#top`) | subtitle di pita bawah |

Urutan diterapkan oleh kompositor (OpenCV) dan panggung (GSAP). Bila tanpa matting, layer diratakan di atas video.

## Field `lapisan` (opsional)

```json
"lapisan": {"mode_video": "cutout", "latar_gerak": ["mesh-glow", "parallax-grid"],
            "mg_belakang": [], "mg_depan": [{"id": "MG_SUBJECT_CALLOUT", "params": {"text": "Ini kuncinya"}}],
            "karakter_25d": [{"id": "kustom:lentera", "params": {"left": 700, "top": 420, "size": 240}}],
            "zona_teks": "atas"}
```

| Kunci | Nilai |
| --- | --- |
| `mode_video` | `asli` (video utuh, tanpa matting, paling ringan) atau `cutout` |
| `latar_gerak` | maks 3 dari `parallax-grid` `mesh-glow` `aurora-flow` `liquid-mesh`; terlihat bila latar asli diganti |
| `mg_belakang` | MG di belakang subjek; butuh cutout |
| `mg_depan` | MG di depan subjek |
| `karakter_25d` | maks 3; `kustom:<nama>` menunjuk `<nama>.svg` di folder proyek. `params`: `left` `top` `size` `gerak` (`diam` untuk statis) |

`asli` tidak boleh dipakai bersama `depth_sandwich`, `subjek.aktif`, `mg_belakang`, atau `FX_SUBJECT_*`.

## Mode A — Talking Head + Stage

Gunakan untuk narasi langsung, penjelasan, opini, kisah nyata, atau pesan yang membutuhkan kredibilitas pembicara. Letakkan headline/ikon/kartu di belakang atau samping. Jika ingin objek benar-benar melintas di belakang pembicara, aktifkan:

```json
"matting": {"enabled": true, "engine": "modnet", "model": "u2netp", "max_width": 576, "sample_every": 5, "edge_feather": 1.2, "background": "mesh-glow"}
```

Subjek bergerak: `subjek-dinamis.md`. Bingkai video: `video-frame.md`.

MODNet ONNX (default) menghasilkan alpha lokal via CPU dengan tepi rambut lebih halus dari U²-NetP; fallback `rembg` U²-NetP / MediaPipe / RVM juga tersedia. Ukuran inferensi 576 px + sampling 1/5 frame adalah profil hemat; hasil mask dapat kurang akurat pada rambut, gerak cepat, objek mirip warna latar, atau tangan yang beririsan. Untuk segmen seperti itu, gunakan background asli atau cutaway B-roll daripada memaksa matting.

## Mode B — Full 2.5D Diorama

Gunakan untuk analogi, metafora, langkah, konteks, dan B-roll ilustratif. Tanpa pembicara. Bangun 3–4 plane: foreground props, main object, midground, far silhouette. `diorama_25d`, `paper_collage`, dan `kinetic_typo` adalah komposisi siap pakai. `FX_DRIFT_25D` memberi parallax/camera drift. Pakai dolly/pan/tilt lembut dan tahan gerak agar narasi tetap terbaca.

## Mode C — Dynamic Split-Screen

Gunakan untuk perbandingan, before/after, poin A-vs-B, atau penjelasan dengan pembicara tetap tampak. Engine menaruh panel grafis di area atas dan video pembicara di panel bawah (subtitle plan 5.6 pindah ke puncak panel bawah). `fokus_y` mengatur titik crop. Area mata/mulut harus tetap di panel pembicara dan tidak boleh tertutup kartu.

## Fallback auto-director & 3-second visual reset

Claude menulis `mode_visual`, partikel, `lapisan`, dan `teks_anim` sendiri. `visual_director.py` hanya mengisi field yang **kosong** dan tidak pernah menimpa nilai tertulis. Setiap sekitar 3 detik engine memberi micro-reset kamera/partikel; ini bukan hard cut dan tidak mengganti adegan. Gunakan perubahan fokus visual kira-kira tiap 2–4 detik bila isi mendukung.

## Safe composition

- Zona aman, jangkar, dan anti-tabrakan: `komposisi-grid.md`.
- Jangan letakkan judul/kartu di mata, mulut, atau gerak tangan penting.
- Jangan pakai split-screen jika crop memotong kepala atau gesture penting.
- Transisi whip/flash harus singkat dan jarang; untuk materi reflektif/personal, pilih cut, soft dissolve, atau drift.
