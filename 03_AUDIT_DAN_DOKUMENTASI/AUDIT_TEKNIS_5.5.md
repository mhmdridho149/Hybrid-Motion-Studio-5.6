# Audit Teknis & Catatan Revisi — Hybrid Motion Studio 5.5

Tanggal audit: 29 Desember 2026  
Sumber: arsip `Hybrid-Motion-Studio.zip` yang diberikan pengguna.  
Ruang lingkup: seluruh source Python/JS/HTML/JSON/BAT/Markdown di luar virtual environment; fokus pada pipeline media → browser stage → frame compositor → FFmpeg → QC/handoff.

## 1. Kesimpulan audit

Arsip sumber memuat source engine yang dapat dikompilasi dan 20 tes unit yang sudah lulus pada lingkungan audit. Namun, arsip **tidak menyertakan log kegagalan render** sehingga satu penyebab historis tidak dapat dipastikan secara forensik. Audit menemukan beberapa celah nyata yang dapat membuat render gagal, memberi pesan error yang tidak cukup diagnostik, atau membiarkan proses anak tetap hidup.

Perbaikan rilis 5.5 menutup celah-celah tersebut. Ini bukan klaim bahwa render end-to-end Windows sudah teruji di komputer pengguna: render berbasis Chromium tetap harus diuji pada mesin target menggunakan media contoh pendek.

## 2. Temuan teknis dan tindakan

### HMS-01 — Cleanup Chromium/FFmpeg decoder dapat terlewati
**Lokasi:** `02_LOCAL_RENDER_ENGINE/engine/scripts/web_renderer.py`, `render_bingkai()`.

Sebelumnya `pang.cek_galat()` dipanggil sebelum `pang.tutup()` dan `dec.kill()`. Jika pemeriksaan JavaScript melempar exception, baris cleanup tidak tercapai. Kegagalan pada tahap ini dapat meninggalkan Chromium/FFmpeg decoder hidup dan mengganggu render berikutnya.

**Perbaikan 5.5:** cleanup dipindahkan ke nested `finally`; browser dan decoder ditutup meskipun pemeriksaan page error gagal. Decoder juga ditunggu dengan timeout dan dipaksa berhenti jika perlu. Inisialisasi decoder/browser memiliki jalur cleanup saat salah satunya gagal.

### HMS-02 — FFmpeg render tidak menyimpan diagnostik terstruktur
**Lokasi:** `02_LOCAL_RENDER_ENGINE/engine/scripts/render_job.py`.

Sebelumnya FFmpeg dijalankan sebagai proses streaming frame. Saat encoder gagal, pengguna hanya mendapat pesan generik `FFmpeg gagal saat encode`, tanpa ringkasan stderr yang dapat membantu menemukan masalah codec, filter, atau input.

**Perbaikan 5.5:** stderr FFmpeg ditulis ke `ffmpeg.stderr.log` di folder proyek sebagai `ffmpeg.stderr.log`; pesan exception menampilkan cuplikan akhir log. Proses diperiksa saat frame dikirim, dihentikan secara aman ketika renderer gagal, dan return code encoder diperiksa.

### HMS-03 — File MP4 sementara belum divalidasi sebelum dipromosikan
**Lokasi:** `02_LOCAL_RENDER_ENGINE/engine/scripts/render_job.py`.

Sebelumnya file temporer dipindahkan menjadi hasil final hanya berdasarkan return code FFmpeg. Belum ada validasi ukuran file dan pembacaan metadata hasil melalui FFprobe.

**Perbaikan 5.5:** file sementara harus ada, berukuran masuk akal, dapat dibaca FFprobe, dan durasinya harus cocok dengan durasi target hasil trim (toleransi dua frame). Baru setelah itu file dipindahkan ke lokasi final. Hasil lama tidak diganti jika validasi gagal.

### HMS-04 — Ambiguitas audio enhanced dapat ditelan diam-diam
**Lokasi:** `02_LOCAL_RENDER_ENGINE/engine/scripts/audio_engine.py`, `cari_vo()`.

Sebelumnya `SystemExit` dari `media_discovery.discover()` ditangkap dan diubah menjadi `{}`. Jika ada beberapa kandidat audio yang ambigu, renderer dapat melanjutkan dengan audio tertanam dari video tanpa memberi tahu bahwa pilihan audio bersih belum terselesaikan.

**Perbaikan 5.5:** exception discovery tidak lagi ditelan. Ambiguitas media menghentikan render dan meminta override `hms_project.json`, sesuai prinsip tidak memilih sumber secara acak.

### HMS-05 — Diagnostik dependensi tidak bersifat fail-fast
**Lokasi:** `hms_cli.py`, `doctor`.

Sebelumnya `doctor` hanya mencetak status modul/browser dan selalu mengembalikan kode sukses. Pengguna dapat mengira lingkungan siap meski Chromium atau modul inti belum tersedia.

**Perbaikan 5.5:** `doctor` mengembalikan exit code gagal bila Python bukan 3.13, FFmpeg/FFprobe tidak ada, modul inti hilang, Chromium Playwright belum terpasang, atau filter FFmpeg `subtitles`/`loudnorm` tidak tersedia. `sidechaincompress` tetap opsional karena engine mempunyai fallback ducking.

### HMS-06 — Ketidakkonsistenan rentang versi Python
**Lokasi:** `0_pasang.bat` dan `hms_cli.py`.

Installer batch meminta Python 3.13, sedangkan jalur instalasi CLI sebelumnya menerima rentang 3.10–3.14. Perbedaan ini dapat menghasilkan lingkungan yang belum diuji.

**Perbaikan 5.5:** jalur instalasi CLI diselaraskan ke Python 3.13, sama dengan installer dan dokumentasi runtime.

### HMS-07 — Distribusi membawa virtual environment mesin tertentu
**Lokasi:** arsip sumber `01_MESIN_LAPTOP/.venv/`.

Arsip sumber menyertakan virtual environment Windows/Python 3.13 beserta cache dan bytecode. Folder ini besar, tidak portabel, dan dapat mengunci path/interpreter mesin pembuat.

**Perbaikan paket:** virtual environment, `__pycache__`, dan `.pyc` tidak disertakan. Paket menyediakan dependency pin dan installer yang membangun `.venv` baru pada komputer pengguna.

## 3. Perubahan struktur paket

```text
Hybrid-Motion-Studio-5.5/
├── 01_CLAUDE_SKILL/
│   └── hybrid-motion-studio/
│       ├── SKILL.md
│       ├── references/
│       ├── contoh/
│       └── scripts/
├── 02_LOCAL_RENDER_ENGINE/
│   ├── engine/
│   │   ├── scripts/
│   │   ├── assets/
│   │   └── tests/
│   ├── proyek/
│   ├── requirements.txt
│   ├── 0_pasang.bat
│   ├── doctor.bat
│   └── PANDUAN_LAPTOP.md
├── 03_AUDIT_DAN_DOKUMENTASI/
└── README.md
```

Instruksi Claude berada di direktori Skill. Kode Python, template stage, aset, dependensi, launcher Windows, dan workspace proyek berada di direktori mesin lokal. Helper validasi yang memang dibutuhkan saat Claude menyusun scene plan tetap berada di Skill; helper engine runtime berada di mesin lokal. Kontrak `scene_plan` tetap v5.4 untuk kompatibilitas, sedangkan rilis paket menjadi 5.5.

## 4. Dependensi runtime

- Python 3.13 64-bit.
- FFmpeg dan FFprobe pada PATH; build harus menyediakan filter `subtitles` (libass) dan `loudnorm`.
- `numpy==2.5.5`
- `Pillow==13.0.0`
- `opencv-python-headless==5.1.0.95`
- `playwright==1.66.1`, diikuti `python -m playwright install chromium`.

Versi pin mengikuti metadata virtual environment yang disertakan di arsip sumber. Browser Playwright dipasang terpisah karena versi browser harus sesuai dengan versi package Playwright.

## 5. Pengujian yang dijalankan saat pengemasan

- Kompilasi seluruh file Python engine.
- Unit tests sumber asli: **20/20 lulus** sebelum perubahan; suite gabungan setelah revisi: **23/23 lulus**.
- Regression tests tambahan: ambiguitas audio tidak boleh diabaikan; cleanup renderer memiliki jalur finally; FFmpeg menghasilkan MP4 sintetis yang dapat dibaca FFprobe.
- Pemeriksaan JavaScript stage: **lulus** (1 inline script); `node --check` untuk particles engine: **lulus**; seluruh file JSON dalam paket dapat diparse.
- Tidak menjalankan render Chromium end-to-end pada Windows dalam lingkungan audit ini.

## 6. Langkah verifikasi pada komputer pengguna

1. Jalankan `0_pasang.bat`.
2. Jalankan `doctor.bat`; seluruh item wajib harus berstatus OK.
3. Buat satu proyek uji berdurasi 10–15 detik, tanpa matting terlebih dahulu.
4. Jalankan `1_siapkan.bat <slug>`, siapkan audio enhanced dan transkrip jika digunakan.
5. Jalankan `1b_buat_handoff.bat <slug>`, masukkan `scene_plan.json`, lalu `2b_cek_rencana.bat <slug>`.
6. Jalankan `2c_pratinjau.bat <slug>` dan tinjau preview.
7. Jika preview benar, jalankan `3_render.bat <slug>` atau `4_render_satu_klik.bat <slug>`.
8. Jika gagal, simpan pesan terminal dan `ffmpeg.stderr.log` (jika sudah tercipta) untuk diagnosis berikutnya.

## 7. Batas klaim

Perbaikan kode dan tes yang disebut di atas benar-benar diterapkan pada source paket ini. Tes FFmpeg sintetis bukan pengganti render video nyata. Keberhasilan akhir pada perangkat pengguna bergantung pada build FFmpeg, instalasi Chromium Playwright, driver/GPU, ruang disk, media input, dan konfigurasi proyek. Tidak ada klaim bahwa render penuh di Windows pengguna telah dijalankan atau lulus.
