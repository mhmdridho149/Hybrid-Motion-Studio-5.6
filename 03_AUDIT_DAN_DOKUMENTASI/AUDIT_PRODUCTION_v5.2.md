# Historical Audit & Acceptance Notes — Hybrid Motion Studio Production 5.2

> Catatan ini merekam cakupan visual/render 5.2. Pembagian kerja dan alur publikasi di dalamnya sudah disempurnakan pada Production 5.3 dan 5.4. Untuk instruksi terbaru, gunakan `WORKFLOW_AUDIT_5.4.md`, `02_LOCAL_RENDER_ENGINE/PANDUAN_LAPTOP.md`, dan Skill `hybrid-motion-studio/SKILL.md`.

Tanggal audit: 28 Desember 2026
Target: Windows 10/11 64-bit, Intel Core i3, RAM 8 GB, Python 3.13, FFmpeg, Playwright/Chromium. Node.js 20+ hanya untuk pemeriksaan JavaScript tambahan.

## Cakupan pembaruan

1. **Z-Space dan matting:** Far BG prosedural, stage layers Midground/Props/Top Overlay, cutout sebagai foreground compositor layer, U²-NetP CPU opsional dengan sampling jarang, feather/temporal blend, grade dan rim light.
2. **Mode 2.5D:** Mode A talking head, B illustrated diorama, C split-screen; CSS perspective 1000px, preserve-3d, GSAP, dan visual reset halus sekitar tiga detik.
3. **Partikel:** ambient-dust, digital-pulse, bokeh-night, rain-mist, rising-sparks; kepadatan dibatasi untuk laptop low-spec.
4. **Aset:** manifest parametrik, katalog FX/MG, ikon HMS orisinal offline, sync Tabler upstream opsional, dan arsip custom SVG tervalidasi.
5. **Audio:** 11 SFX prosedural 48 kHz mono PCM; BGM mood folders dan downloader/catalog Openverse dengan allowlist; FFmpeg sidechain ducking dan fallback envelope.
6. **Subtitle/thumbnail:** subtitle ASS word-highlight jika timing word-level tersedia; safe-zone; clean trimming berbasis timebase, voice markers, output frame count; thumbnail JPEG 1280×720.
7. **Publikasi:** generator 3 judul/hook, deskripsi, caption, pinned comment, tags/hashtags untuk YouTube Shorts, YouTube Long, Facebook Reels, Instagram Reels, dan TikTok.

## Keputusan arsitektur untuk laptop 8 GB

- `rembg[cpu]` tidak dipasang pada instalasi dasar. Jalankan `0b_pasang_matting.bat` hanya bila memerlukan cutout.
- U²-NetP menggunakan CPU, max width default 576, serta inferensi jarang. Model akan diunduh pada pemakaian pertama; setelah itu inference lokal.
- MediaPipe/RVM bukan dependensi wajib. Ketersediaan wheel/model bersifat opsional.
- Renderer menangkap layer per frame untuk menjaga tween GSAP/partikel tetap bergerak. Ini lebih akurat daripada cache statis, tetapi lebih lambat. Mode A + matting memerlukan dua layer captures.
- Output 30 fps menggunakan hitungan frame eksplisit; audio final 48 kHz diselaraskan pada 1.600 sampel per frame. Renderer tidak menduplikasi frame jika video sumber EOF lebih cepat daripada durasi rencana.

## Hasil tes yang dijalankan

- Python `compileall` untuk seluruh skrip mesin dan skill.
- `unittest` kontrak produksi + Voice Marker: 14/14 tes lulus, termasuk seluruh kombinasi alias mulai/potong, mode A/B/C, validasi versi, dan pemeriksaan XML SVG.
- Scene plan contoh release 5.2: tanpa error/peringatan; manifest dengan release mismatch ditolak.
- Node syntax check untuk JavaScript inline template dan `particles-engine.js`.
- Pembuatan 11 SFX: seluruhnya WAV PCM mono 48 kHz.
- Uji audio sintetis: hasil 3 detik menghasilkan 144.000 sampel stereo 48 kHz tepat.
- Uji thumbnail sintetis: JPEG 1280×720 valid.
- Uji paket publikasi: lima kelompok platform dan bagian metadata yang diperlukan tersedia.
- Uji struktur ZIP dan file ZIP akan diverifikasi sebelum rilis.

## Batas pengujian yang harus dinyatakan

- Lingkungan audit memblokir navigasi Chromium Playwright ke `file://` dan `localhost` (`ERR_BLOCKED_BY_ADMINISTRATOR`). Karena itu render browser/MP4 penuh tidak dapat diuji end-to-end di lingkungan audit ini.
- Belum dilakukan benchmark waktu/RAM pada laptop Windows Core i3/RAM 8 GB yang sebenarnya. Performa nyata dipengaruhi codec, SSD/HDD, CPU, kompleksitas stage, dan opsi matting.
- Matting bergantung pada pemasangan `rembg[cpu]` dan unduhan model U²-NetP pertama kali. Kualitas mask rambut, jari, gerak cepat, dan kondisi pencahayaan tetap memerlukan QC.
- Ikon offline yang disertakan adalah ikon HMS orisinal, bukan salinan upstream Tabler. Sinkronisasi resmi Tabler tersedia melalui script saat laptop terhubung internet, beserta file lisensinya.
- Tidak ada BGM pihak ketiga yang disertakan. Katalog/downloader membutuhkan token Openverse dan konfirmasi/verifikasi halaman lisensi untuk setiap track. CC BY/CC BY-SA memerlukan atribusi sesuai lisensi.

## Rekomendasi uji penerimaan pertama pada laptop

1. Jalankan `0_pasang.bat`, kemudian `hms_cli.py doctor`.
2. Jalankan proyek uji berdurasi 10–15 detik tanpa matting untuk memastikan Chromium lokal, komposit, encoding, audio, subtitle, thumbnail, dan publikasi.
3. Pasang matting opsional, aktifkan Mode A pada satu adegan, lalu uji 5–10 detik untuk melihat tepi rambut, bahu, dan tangan.
4. Periksa frame pertama/terakhir, durasi MP4, sinkronisasi VO, safe zone subtitle, dan output `paket_publikasi.md` (historical 5.2; moved to Claude in 5.3).
5. Baru setelah uji pendek stabil, lanjutkan video panjang.

Catatan: poin publikasi dan langkah uji pada dokumen ini menggambarkan alur 5.2. Pada 5.3, laptop tidak lagi membuat paket publikasi dan alur ingest tidak lagi membuat MP3 duplikat; lihat `WORKFLOW_AUDIT_5.3.md`.
