# Komposisi Grid 9:16

Dipakai saat menyutradarai. Tujuannya: setiap adegan punya koordinat eksplisit dan proporsional terhadap posisi subjek.

## Kanvas dan zona

| Area | Nilai (px, kanvas 1080×1920) | Normal 0–1 |
| --- | --- | --- |
| Zona aman teks/UI | x 65–907, y 269–1440 | x 0.06–0.84, y 0.14–0.75 |
| Pita subtitle (dikosongkan engine) | y 1270–1440 | y 0.66–0.75 |
| Panel pembicara split screen | y 780–1920 | y 0.41–1 |

Ruang efektif teks bila ada subtitle: **y 269–1270**.

## Jangkar 9 titik (di dalam zona aman)

| | kiri (x 65) | tengah (x 486) | kanan (x 907) |
| --- | --- | --- | --- |
| atas (y 269) | kiri-atas | tengah-atas | kanan-atas |
| tengah (y 854) | kiri-tengah | pusat | kanan-tengah |
| bawah (y 1270) | kiri-bawah | tengah-bawah | kanan-bawah |

## Proporsi

| Materi | Tinggi subjek | Ruang kosong | Fokus visual |
| --- | --- | --- | --- |
| Reflektif / personal | 40–55% | besar, minimal satu sisi penuh | 1 |
| Edukasi / data | 40–50% | padat tetapi berjenjang | 2–3 |
| Hook / ajakan | 55–70% | cukup untuk satu headline | 1 |

Rekaman talking-head biasa mengisi ±65% tinggi layar mulai y≈0.25. Untuk memberi ruang teks di atas kepala, turunkan subjek (`subjek.pos.y` 0.70–0.74).

## Wajib per adegan

| Field | Isi | Catatan |
| --- | --- | --- |
| `zona_teks` | `atas` `tengah` `bawah` `kiri` `kanan` | wajib bila ada teks/UI (validator 5.6 memperingatkan) |
| `subjek_pos` | `kiri` `tengah` `kanan` | posisi pembicara di layar; dipakai juga sebagai perkiraan bila matte tidak ada |
| `clearance` | 0–200 px, bawaan 40 | jarak minimal area subjek ke teks/UI; < 40 diperingatkan |
| koordinat | `subjek.pos`, `bingkai_video.rect`, atau `left/top/width` pada MG | tulis angka, jangan mengandalkan default |

`subjek_pos` sendiri tidak menggeser subjek; gerak hanya lewat `subjek.aktif` (lihat `subjek-dinamis.md`).

Pasangan yang lazim: subjek kanan → teks kiri; subjek tengah → teks atas; subjek bawah (y besar) → headline atas.

## Anti-tabrakan di engine

Aktif untuk plan `version: "5.6"` (atau adegan yang memakai field tata letak baru). Plan 5.4 dirender seperti dulu.

1. Area terlarang = alpha matte subjek (sepanjang keyframe) + `clearance`, atau siluet perkiraan bila tanpa matte; bingkai video dan panel split juga terlarang.
2. Elemen yang sudah bebas, di zona aman, dan sesuai `zona_teks` (atau berkoordinat eksplisit) dibiarkan.
3. Selain itu dipindah ke ruang bebas terdekat jangkar zona, dikecilkan bila perlu.
4. Tidak ada ruang: diturunkan ke belakang cutout; tanpa cutout: posisi tumpang tindih terkecil + PERINGATAN.
5. Subjek bergerak menimpa elemen depan 6 frame beruntun: elemen diturunkan ke belakang.

Teks raksasa `depth_sandwich` memang boleh tertutup subjek; engine memperingatkan bila tertutup lebih dari ±35%.

Tidak dipindahkan: judul di dalam panel split (tetap jadi rintangan), `custom_visual` mandiri di luar kartu, dan subtitle. Atur sendiri koordinatnya.

Hasil penyesuaian dicatat di `LAPORAN_KOMPOSISI.json`. Itu tanda rencana perlu diperbaiki, bukan hal yang boleh diabaikan: tujuan sutradara adalah laporan kosong.
