# Thumbnail

`thumbnail.jpg` 1280×720 dirender laptop dari brief `thumb` di `scene_plan.json`.

```json
"thumb": {"detik": 1.2, "teks": "MULAI DARI YANG KECIL", "layout": "left", "text_side": "auto", "varian": "berlapis"}
```

| `varian` | Hasil |
| --- | --- |
| `klasik` (bawaan) | tampilan lama: frame/cutout penuh, teks di atasnya |
| `berlapis` | latar tematik + cutout dengan rim + kolom teks terpisah; tanpa mask otomatis menjadi `bingkai` |
| `bingkai` | rekaman dalam bingkai di satu sisi, teks di sisi lain; tidak butuh matting |

Pada `berlapis`/`bingkai`, teks tidak menyentuh subjek; `text_side` `right` menaruh teks di kanan (`auto` = kiri). Pilih `detik` saat ekspresi jelas dan mata terbuka. Headline harus mewakili isi. Aturan kreatif: `subtitle-thumbnail-publishing.md`.
