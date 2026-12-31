# Jalur B — `custom_visual`

Gunakan bila metafora, objek, ilustrasi, atau gerak yang dibutuhkan belum tersedia di FX/MG/SVG-kit. Kirim satu SVG vektor ringkas dan tween deklaratif GSAP yang hanya menargetkan elemen di dalam scene.

```json
"custom_visual": {
  "svg": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 600 360\"><circle class=\"orbit\" cx=\"180\" cy=\"180\" r=\"70\" fill=\"var(--aksen)\"/></svg>",
  "gsap": [{"target":".orbit","ke":{"rotation":180,"transformOrigin":"50% 50%"},"mulai":0.2,"durasi":1.2,"ease":"power2.inOut"}],
  "save_as":"orbit-refleksi"
}
```

## Kontrak

- Root wajib `<svg viewBox="...">`. Gunakan bentuk vektor, warna tema `var(--aksen)`, `var(--aksen2)`, `var(--teks)` dan class unik.
- Elemen diperbolehkan: bentuk SVG dasar, grup, teks, gradient, clip/mask, filter dasar. Jangan menggunakan `<script>`, `<foreignObject>`, event handler, import, `javascript:`, URL eksternal, atau resource jarak jauh.
- Selector GSAP hanya `.class` / `#id` sederhana (opsional satu tingkat selector gabungan). Tidak ada fungsi, callback, `eval`, atau JavaScript kustom.
- Gunakan properti transform/opacity yang aman seperti `x`, `y`, `rotation`, `scale`, `scaleX`, `scaleY`, `opacity`, `transformOrigin`, dan `strokeDashoffset`.
- `mulai` adalah detik lokal scene. `durasi` adalah durasi tween, bukan timestamp video.
- `save_as` opsional, huruf kecil/angka/garis. Saat render berhasil, mesin mengarsipkan SVG ke `engine/assets/svg-kit/` tanpa menimpa file yang sudah berbeda.
- Buat satu ilustrasi bermakna per scene; hindari SVG masif, base64, filter kompleks, atau ratusan path yang membebani Chromium.

## Karakter 2.5D

Untuk prop/karakter yang berdiri sendiri, taruh `<nama>.svg` di folder proyek dan panggil `lapisan.karakter_25d` dengan `id: "kustom:<nama>"`. Aturan keamanan SVG di atas berlaku.

## Jalur kreatif yang disarankan

1. Definisikan satu metafora visual yang langsung terbaca.
2. Bentuk silhouette dan hierarki fokus sebelum menambah detail.
3. Gunakan 1–3 lapisan visual dan satu aksi gerak utama.
4. Periksa keterbacaan pada layar ponsel dan safe zone.
5. Gunakan ID `save_as` agar aset yang bermanfaat dapat digunakan ulang.
