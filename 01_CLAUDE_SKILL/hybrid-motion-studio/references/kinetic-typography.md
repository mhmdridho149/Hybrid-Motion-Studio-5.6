# Kinetic Typography

Teks overlay menegaskan gagasan, bukan menyalin subtitle.

## Aturan

| Aturan | Batas |
| --- | --- |
| Panjang | ≤ 6 kata per baris (`depth_sandwich` ≤ 3 kata × 3 baris) |
| Jumlah gaya | satu gaya per adegan |
| Ease | `power2.out`; hindari pantulan berlebihan |
| Stagger | 0.06 dtk bawaan (0.02–0.4) |
| Materi reflektif | `reveal` atau `fade`, tanpa `pop` |

## Field `teks_anim`

```json
"teks_anim": {"gaya": "stagger", "masuk": "naik", "per_kata": true, "ease": "power2.out", "stagger": 0.06}
```

| `gaya` | Kegunaan |
| --- | --- |
| `stagger` | kata muncul berurutan; umum |
| `reveal` | tersingkap dari mask; tenang dan bersih |
| `track` | jarak huruf merapat; judul pendek |
| `type` | ketik huruf; hanya ≤ 28 karakter, selebihnya jadi stagger |
| `none` | tanpa animasi kata |

`masuk`: `naik` `kiri` `kanan` `pop` `fade`.

Berlaku pada judul/teks adegan serta `MG_KINETIC_TITLE` dan `MG_MASK_REVEAL`.

## Sinkron dengan ucapan

- Engine memakai `.words.json` **hanya** bila semua baris di layar ditemukan sebagai kata berurutan di jendela adegan, sempat terbaca ≥ 1 detik, dan urutan barisnya tidak terbalik.
- Selain itu dipakai ritme stagger biasa. Jangan menjanjikan presisi per kata.
- Agar tersinkron, tulis teks persis seperti yang diucapkan. `"sinkron_kata": false` mematikannya.
- Claude tidak perlu menerima `.words.json`; penyelarasan dilakukan laptop.

## MG tipografi

| ID | Parameter |
| --- | --- |
| `MG_KINETIC_TITLE` | `text`, `size` 48–140 |
| `MG_WORD_STAGGER` | `items` (≤ 6) atau `text` |
| `MG_MASK_REVEAL` | `text` |
| `MG_SUBJECT_CALLOUT` | `text`, `sisi` kiri/kanan |
| `MG_CAPTION_STRIP` | `text`, `kicker` |

Semua menerima `left`, `top`, `width` (px). `MG_CAPTION_STRIP` bawaannya di y 1180, dekat pita subtitle: pindahkan bila adegan bersubtitle padat.
