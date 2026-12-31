# Komponen dan aset pihak ketiga

- **Inter fonts:** SIL Open Font License; notice ada di `engine/assets/fonts/OFL.txt`.
- **GSAP:** vendor JavaScript dibundel pada `engine/assets/vendor/gsap.min.js`. Periksa ketentuan resmi GSAP saat redistribusi/penggunaan; jangan menghapus notice lisensinya.
- **OpenCV, NumPy, Pillow, Playwright:** paket Python pihak ketiga; masing-masing mempertahankan lisensi upstream melalui distribusi paket.
- **MODNet (ONNX):** engine matting default. Runtime `onnxruntime` (Apache-2.0); model `modnet.onnx` mengikuti lisensi upstream (Apache-2.0).
- **rembg/U²-NetP:** dependensi/model matting opsional (cadangan). Paket Python dipasang terpisah; unduhan model pertama kali mengikuti ketentuan model/upstream.
- **SFX:** file yang dibuat oleh `engine/scripts/sfx_synth.py` dan `generate_assets.py` adalah sintesis orisinal HMS, dilepas CC0 1.0 sesuai `engine/assets/sfx/LICENSE.md`.
- **Ikon `assets/icons/`:** SVG orisinal HMS, MIT License (lihat file `LICENSE` di folder ikon). Ikon tersebut bukan salinan resmi Tabler. `sync_tabler_icons.py` dapat mengunduh ikon Tabler resmi ketika internet tersedia; sertakan upstream `TABLER_LICENSE.txt`.
- **BGM:** tidak ada rekaman musik pihak ketiga dibundel secara otomatis. Openverse hanya dipakai untuk pencarian/katalog; metadata harus diverifikasi manual. Simpan sidecar lisensi dan atribusi untuk setiap track.
- **Konten pengguna:** hak atas video, foto, suara, transkrip, font, musik, dan aset yang dimasukkan ke folder proyek tetap menjadi tanggung jawab pengguna.
