# Asset Library — Parameter, Icons, Props

## Golden rule hemat token

Manifest memanggil komponen dari `engine/`; jangan menulis ulang path SVG, CSS, atau kode animasi per episode. Pilih satu komponen utama + paling banyak dua aksen pendamping pada satu scene. Ubah parameter untuk variasi desain.

## FX camera/effect

- `FX_PUNCH_IN`: parameter `amount` (0–0.25), `decay` (detik); penekanan lembut.
- `FX_DRIFT_25D`: `amount` (px, aman 6–18); parallax kamera.
- `FX_WHIP_PAN`: `duration` (0.08–0.7), `strength` (0.25–1.5); transisi cepat, gunakan hemat.
- `FX_FLASH_CUT`: `duration` (0.04–0.5), `strength` (0–1); flash pendek.
- `FX_FILM_GRADE`: `contrast`, `saturation`, `warmth`; jaga warna kulit natural.
- `FX_BG_DEPTH`: aktifkan jalur depth/matting untuk komposisi `depth_sandwich`; pastikan AI matting tersedia atau sediakan fallback.
- `FX_ZOOM_BREATHE`: `amount` (0–0.06), `rate`; napas zoom lembut.
- `FX_PARALLAX_TILT`: `amount` (px 0–30); parallax kamera diagonal.
- `FX_SHAKE_SOFT`: `amount` (0–18), `decay`; guncangan halus yang mereda.
- `FX_RGB_SPLIT`: `amount` (0–24), `duration`; pemisahan kanal RGB (glitch) di kompositor.
- `FX_VIGNETTE_PULSE`: `strength` (0–1), `rate`; vignette berdenyut halus.
- `FX_SUBJECT_SLIDE`: `dari` (kiri/kanan), `durasi` (0.15–2), `jarak` (fraksi lebar); butuh cutout.
- `FX_SUBJECT_ZOOM_POP`: `amount` (0–0.2), `duration`; butuh cutout.
- `FX_SUBJECT_GLOW_RIM`: `warna`, `tebal`, `glow`; butuh cutout.
- `FX_FRAME_FLOAT`: `amount` (px 0–30), `rate`; butuh `bingkai_video`.

## Motion graphics

- `MG_HOOK_BANNER`: banner hook.
- `MG_VOX_CUTOUT`: audio waveform/presenter callout.
- `MG_KINETIC_SUB`: blok teks dinamis.
- `MG_STAT_COUNTER`: angka/indikator; data harus bersumber.
- `MG_CALLOUT_PIN`: penunjuk detail/lokasi.
- `MG_LOWER_THIRD`: nama/konteks pembicara.
- `MG_DUST_PARTICLES`: aksen partikel DOM; gunakan lebih sedikit jika Canvas particle aktif.
- `MG_PAPER_GRAIN`: tekstur kertas.
- `MG_GLASS_CARD`: `title`, `text`, `left`, `top`, `width`.
- `MG_PHONE_MOCKUP`: `header`, `messages` (1–3 string, maks 72 karakter per pesan).
- `MG_PROGRESS`: `label`, `value` (0–100).
- `MG_HIGHLIGHT`: `left`, `top`; underline animasi.
- `MG_ICON_PROP`: `icon`, `left`, `top`, `size`.
- `MG_TICKER`: `text` atau `items` (daftar); ticker berjalan di bawah.
- `MG_QUOTE_CARD`: `text`, `by`; kartu kutipan.
- `MG_BEFORE_AFTER`: `left`, `right`, `left_label`, `right_label`; panel banding.
- `MG_CHECKLIST`: `items` (daftar, maks 5); daftar centang beranimasi.
- `MG_ARROW_FLOW`: `items` (daftar, maks 4); alur langkah berpanah.
- `MG_COUNTDOWN`: `from` (angka), `duration`; hitung mundur besar.
- `MG_CTA_BUTTON`: `text`; tombol ajakan berdenyut.
- `MG_TIMELINE_STRIP`: `labels` (daftar) atau `label`/`label2`, `value` (0–100); strip timeline.
- `MG_KEYWORD_PILL`: `items` (daftar, maks 6); pil kata kunci.
- `MG_FRAME_CHROME`: `gaya` (sudut/jendela/garis), `label`; bingkai hias mengikuti `bingkai_video`.
- `MG_KINETIC_TITLE`: `text`, `size` (48–140).
- `MG_WORD_STAGGER`: `items` (maks 6) atau `text`.
- `MG_MASK_REVEAL`: `text`; tersingkap dengan garis aksen.
- `MG_SUBJECT_CALLOUT`: `text`, `sisi` (kiri/kanan).
- `MG_CAPTION_STRIP`: `text`, `kicker`.

Pada adegan 5.6, `left`, `top`, `width` (px) berlaku untuk semua MG kecuali `MG_FRAME_CHROME`.

Komponen UI menerima parameter sederhana. Jika butuh data, cantumkan `sumber` yang benar pada komponen data; jangan membuat statistik atau indikator angka seolah-olah nyata tanpa sumber.

## SFX

Sintesis orisinal (CC0) di `assets/sfx/`. ID: `whoosh_soft`, `whoosh_fast`, `pop_card`, `type_click`, `impact_low`, `wisdom_chime`, `shimmer`, `ambient_room_tone`, `rising_sparks`, `paper_tear`, `counter_tick`; tambahan 5.6: `riser_soft` (menuju puncak), `whoosh_deep` (transisi berat), `chime_rise` (penutup hangat). Engine menyamakan puncak SFX (kecuali ambient), jadi `volume` mengatur porsi relatif.

## Transisi

`potong`, `whip`, `pudar`, `slide`, `iris`, `glitch`, `wipe`, `liquid`, `morph`, `zoom_blur`, `slide_up`, `dissolve_soft`. Atur lama dengan `transisi_durasi`; pemilihan menurut nuansa: `transisi-adaptif.md`.

## Icons

Engine mencari ikon bernama di `assets/icons/`, `assets/svg-kit/`, lalu ikon lokal proyek. Gunakan `icon` dengan nama file tanpa ekstensi, misalnya `smartphone`, `heart-handshake`, `chart-line`, `book-open`, `shield-check`. Template dapat memanggil ikon dengan spring pop, soft glow, atau stroke draw sesuai komposisi.

Bundel offline saat ini adalah **ikon orisinal HMS kompatibel API Tabler**, bukan salinan upstream Tabler. `sync_tabler_icons.py` dapat mengambil ikon Tabler resmi saat internet tersedia dan menyimpan lisensi upstream. Tabler Icons memakai MIT; simpan file lisensi bersama ikon. Jangan menyebut ikon buatan HMS sebagai Tabler resmi.

```bash
python engine/scripts/sync_tabler_icons.py smartphone heart-handshake chart-line
```

## Custom visual

Pakai `custom_visual` hanya bila katalog tidak cukup. Bentuk ringkas: `svg`, `gsap`, opsional `save_as`. SVG harus ber-viewBox, elemen/atribut aman, tanpa script, event handler, data URL, font eksternal atau resource jaringan. GSAP hanya deklaratif pada selector sederhana. Validator menolak properti/selector di luar allowlist. Semua SVG sukses disimpan tanpa menimpa file berbeda.

## Prinsip variasi

Variasikan tata letak, crop, palet, jarak, urutan masuk, skala, kedalaman, fokus, dan timing. Jangan memakai kombinasi kartu/banner/ikon yang sama pada setiap adegan. Jangan menambah efek hanya agar ramai.
