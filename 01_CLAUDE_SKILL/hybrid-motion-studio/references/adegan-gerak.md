# Scene plan 5.6 (kompatibel 5.4) — arahan sutradara

Semua timestamp pada `mulai`, `selesai`, dan `potong` mengikuti timeline video **asli** (rekaman/normalkan) serta SRT **sebelum pemangkasan**. Scene dapat memiliki sela A-roll polos. Output dasar 1080×1920, 30 fps.

## Akar JSON

Wajib: `versi` (3–6; tulis 6), `slug`, `pilar`, `humor_mode` (`auto|ringan|mati`), `durasi`, `tema`, `adegan`.
Opsional: `version` (tulis `"5.6"`), `potong`, `kata_kunci`, `musik`, `benih`, `thumb`, `matting`, `particles`.

Tema: `motivasi`, `edukasi`, `dokumenter`, `dongeng`, `promo`, `hening`. `tema_override`: `bg`, `bg2`, `kartu`, `teks`, `aksen`, `aksen2`, `sudut`, `garis`, `bayang`, `font`.

## Komposisi scene

| Komposisi        | Kegunaan                                                               |
| ---------------- | ---------------------------------------------------------------------- |
| `aroll`          | wajah/narator menjadi fokus; punch-in seperlunya                       |
| `floating_card`  | poin, judul, ikon, data, UI, visual kustom                             |
| `depth_sandwich` | teks/ilustrasi di belakang subjek; ruang di belakang kepala diperlukan |
| `split_screen`   | A-roll dan panel grafis terpisah                                       |
| `diorama_25d`    | metafora/suasana layar penuh, empat lapis parallax                     |
| `paper_collage`  | memori, contoh, artefak, foto atau ilustrasi                           |
| `kinetic_typo`   | kata/frasa kunci dengan timing ekspresif                               |
| `video_frame`    | rekaman di dalam bingkai beranimasi + ruang teks (`video-frame.md`)    |

Scene wajib: `id`, `mulai`, `selesai`, `komposisi`. Opsional: `transisi`, `zoom`, `sisi`, `fokus_y`, `judul`, `aksen`, `teks`, `subtitle`, `data`, `ui`, `latar`, `ikon`, `gambar`, `fx`, `mg`, `custom_visual`.

Field 5.6 (semua opsional):

| Field | Rujukan |
| --- | --- |
| `subjek_pos`, `zona_teks`, `clearance` | `komposisi-grid.md` |
| `subjek` | `subjek-dinamis.md` |
| `lapisan` | `z-space-and-modes.md` |
| `teks_anim` | `kinetic-typography.md` |
| `transisi_durasi` | `transisi-adaptif.md` |
| `bingkai_video` | `video-frame.md` |

## Data, UI, aset

- `data`: `{jenis: batang|donat|angka, items:[{label,nilai}], satuan?, sumber}`. Sumber wajib jelas dan dapat ditelusuri; jangan membuat angka ilustratif tampak sebagai data nyata.
- `ui`: `{jenis: chat|notifikasi|kutipan, nama?, pesan:[{dari?,teks}]}`. UI rekaan bukan bukti percakapan nyata; jangan meniru identitas/antarmuka secara menyesatkan.
- `ikon`: gunakan nama dari `references/library-catalog.md` atau basename SVG di folder proyek.
- `gambar`: file lokal milik/punya izin pengguna. Konteks visual harus jujur; rekonstruksi diberi penanda bila berpotensi disangka dokumentasi asli.

## FX, MG, dan Jalur B

- Jalur A: `fx:[{id,params}]` dan `mg:[{id,params}]`. Gunakan ID katalog persis; parameter hanya saat ada kebutuhan artistik.
- Transisi: `potong|pudar|whip|wipe|slide|iris|glitch|liquid|morph|zoom_blur|slide_up|dissolve_soft`. Lihat `transisi-adaptif.md`.
- Jalur B: `custom_visual:{svg,gsap?,save_as?}`. SVG harus aman dan ringkas; GSAP hanya tween deklaratif. Lihat `references/custom-visual.md`.
- ID katalog dan nilai parameter: `references/library-catalog.md`.
- `custom_svg`/`custom_gsap` merupakan kunci kompatibilitas lama; untuk rencana baru gunakan `custom_visual`.

## Prinsip penyutradaraan

Satu scene = satu gagasan visual. Variasikan ritme dan komposisi; jangan ganti layar secara mekanis setiap beberapa detik. Jaga wajah/narasi dominan saat pesan bersifat personal. Teks overlay tidak menyalin seluruh subtitle (≤ 6 kata per baris). Terapkan safe zone `x 65–907, y 269–1440` dan tulis koordinat/`zona_teks` eksplisit: engine mengeksekusi, bukan merancang. Sisakan ruang visual untuk platform UI. Pilih transisi sesuai energi, bukan sekadar variasi.
