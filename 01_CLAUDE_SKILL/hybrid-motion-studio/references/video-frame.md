# Bingkai Video

Menaruh rekaman asli di dalam bingkai yang posisi, ukuran, dan animasinya diatur.

## Kapan

| Kebutuhan | Pilihan |
| --- | --- |
| Penjelasan dengan banyak teks/data | komposisi `video_frame` |
| Kartu yang "memuat" video | `floating_card` + `bingkai_video` (`urutan: "depan"`) |
| Perbandingan dengan pembicara tetap tampak | `split_screen`; tambah `bingkai_video` bila panel bawah ingin berbingkai |

Tidak berlaku pada komposisi layar penuh (`diorama_25d`, `paper_collage`, `kinetic_typo`). Default Mode A; matting tidak wajib.

## Field `bingkai_video`

```json
"bingkai_video": {
  "aktif": true, "sumber": "asli",
  "rect": [{"t": 0, "x": 0.07, "y": 0.15, "w": 0.77, "h": 0.36, "r": 32}],
  "gerak": "float",
  "gaya": {"radius": 32, "border": {"warna": "var(--aksen)", "tebal": 4}, "bayang": true, "glow": 18, "grade": "natural"},
  "isi_gambar": "cover"
}
```

| Kunci | Nilai |
| --- | --- |
| `sumber` | `asli` (utuh) atau `cutout` (orang tanpa latar di dalam bingkai, butuh matte) |
| `rect[]` | `x,y,w,h` normal 0–1 (wajib), `t`, `r` 0–160 px, `rot` −20–20; maks 16 keyframe |
| `gerak` | `static` `float` `slide-in` `slide-out` `zoom` `tilt` |
| `gaya.grade` | `natural` atau `kino` |
| `isi_gambar` | `cover` (penuh, terpotong) atau `contain` (utuh, latar buram) |
| `urutan` | `belakang` (bawaan, di bawah teks) atau `depan` (menimpa kartu) |

Bawaan bila `rect` kosong: x 0.07, y 0.18, w 0.77, h 0.42.

## Aturan

- Jaga bingkai di zona aman: x ≥ 0.061, x+w ≤ 0.84, y ≥ 0.14, y+h ≤ 0.75. Di luar itu diperingatkan.
- Sisakan ruang teks: bila ada subtitle, teks harus muat antara bawah bingkai dan y 0.66 (h ≤ 0.36 untuk teks di bawah).
- Mata dan mulut tidak boleh terpotong: atur `fokus_y` (bawaan 0.40) dan cek preview.
- `subjek.aktif` bersama `sumber: "asli"` menampilkan orang dua kali; pilih salah satu. Bila keduanya sengaja dipakai, cutout digambar di depan bingkai.

## Pendamping

| ID | Parameter |
| --- | --- |
| `MG_FRAME_CHROME` | `gaya` sudut/jendela/garis, `label` |
| `FX_FRAME_FLOAT` | `amount` 0–30 px (10), `rate` (0.3) |
