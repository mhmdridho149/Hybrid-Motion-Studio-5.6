# BGM catalogue (license-aware)

Folder dibagi berdasarkan mood. Tidak ada musik pihak ketiga yang dibundel tanpa bukti lisensi yang dapat diperiksa. Masukkan file pilihan ke subfolder mood dan catat metadata lisensi di `catalog.json`.

Sumber penemuan yang didukung: Openverse Audio. Openverse menyatakan koleksinya berlisensi Creative Commons atau public domain, tetapi memperingatkan bahwa metadata lisensi tidak selalu akurat; karena itu pengguna tetap wajib memeriksa halaman sumber sebelum pemakaian komersial. Filter otomatis mengecualikan lisensi non-komersial dan no-derivatives.

Gunakan `python engine/scripts/bgm_catalog.py search "warm piano hopeful" --mood warm-story`, lalu `download ID --confirm-license`. Hanya CC0, Public Domain Mark, CC BY, dan CC BY-SA yang masuk allowlist; untuk CC BY/SA, atribusi harus dipertahankan di paket publikasi.
