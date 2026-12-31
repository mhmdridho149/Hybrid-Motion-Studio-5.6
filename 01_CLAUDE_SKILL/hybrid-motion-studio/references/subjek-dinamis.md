# Subjek Dinamis

Membuat pembicara ikut menjadi elemen motion. Butuh alpha matte; matting adalah tahap utama untuk adegan bergerak.

## Kapan dipakai

| Situasi | Pilihan |
| --- | --- |
| Pergantian gagasan, hook, penekanan | `masuk`, `zoom-in`, `pop-up` |
| Memberi ruang untuk teks/prop | `geser`, atau `pos` dengan x/y berbeda |
| Cerita tenang, pengakuan personal | `zoom-in` sangat halus (skala ≤1.08) atau tanpa gerak |
| Adegan statis tanpa elemen di belakang | jangan pakai; set `lapisan.mode_video: "asli"` (render lebih ringan) |

Satu gerak bermakna per adegan, seirama dengan perubahan fokus narasi.

## Field `subjek`

```json
"subjek": {
  "aktif": true,
  "gerak": "geser",
  "pos": [{"t": 0, "x": 0.5, "y": 0.62, "skala": 1.0}, {"t": 0.8, "x": 0.62, "y": 0.70, "skala": 1.04}],
  "tepi": {"jenis": "rim", "warna": "var(--aksen)", "tebal": 6, "glow": 24},
  "bayang": true
}
```

| Kunci | Nilai |
| --- | --- |
| `gerak` | `masuk` `geser` `zoom-in` `zoom-out` `pop-up` `keluar` (preset bila `pos` kosong) |
| `pos[].t` | detik lokal adegan, urut |
| `pos[].x, y` | posisi titik acuan subjek, normal 0–1. **x 0.5, y 0.62 = posisi rekaman asli** |
| `pos[].skala` | 0.5–1.6 (aman 0.9–1.15) |
| `pos[].rotasi` | −15–15 derajat (jarang) |
| `tepi.jenis` | `outline` `glow` `rim` `none` |

Bila `pos` diisi, `gerak` hanya menjadi keterangan; angka `pos` yang dijalankan.

**Potongan badan:** video berhenti di tepi bawah. Jaga `y + 0.38 × skala ≥ 1` agar potongan tidak terlihat (validator memperingatkan). Jangan menaikkan subjek; turunkan atau geser.

## FX pendamping

| ID | Parameter (bawaan) |
| --- | --- |
| `FX_SUBJECT_SLIDE` | `dari` kiri/kanan, `durasi` (0.55), `jarak` (0.35) |
| `FX_SUBJECT_ZOOM_POP` | `amount` 0–0.2 (0.08), `duration` (0.45) |
| `FX_SUBJECT_GLOW_RIM` | `warna`, `tebal` (8), `glow` (28) |

## Matting dan fallback

- Matting bawaan aktif bila plan tidak menulis blok `matting`; engine `modnet`, cadangan rembg → MediaPipe → RVM.
- `matting.enabled: false` selalu dipatuhi: subjek tidak bergerak dan latar asli dipakai.
- Mask dinilai tiap frame (luas, ketegasan tepi, lompatan). Tiga kali buruk berturut-turut: adegan itu kembali ke latar asli; hanya zoom-in yang tetap jalan.
- Risiko tinggi: rambut halus, gerak cepat, tangan beririsan, warna baju mirip latar. Untuk bagian seperti itu jangan minta gerak subjek.
- Saat subjek bergerak, latar asli diganti latar prosedural (`matting.background`, `lapisan.latar_gerak`), karena latar asli masih memuat bayangan orangnya.

Selalu lihat preview sebelum menyetujui adegan bersubjek dinamis.
