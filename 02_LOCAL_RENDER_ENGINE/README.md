# Hybrid Motion Studio — Local Render Engine 5.6 (Final Render Executor)

Engine ini **eksekutor deterministik**: merender persis yang ditulis di `scene_plan.json` dan tidak merancang adegan. Runtime Windows untuk auto-discovery media, sinkronisasi, Voice Marker, compositing, mixing, render MP4, thumbnail, QC, dan handoff.

Mulai dari `PANDUAN_LAPTOP.md`. Jalankan `0_pasang.bat` satu kali, lalu `doctor.bat` sebelum produksi. Runtime membutuhkan Python 3.13 64-bit, FFmpeg/FFprobe dengan filter `subtitles` dan `loudnorm`, serta Chromium yang dipasang melalui Playwright.

**Baru 5.6:** subjek dinamis, bingkai video (`video_frame`), anti-tabrakan teks vs subjek, lapisan L1–L5, kinetic typography, lima transisi, keseimbangan SFX, thumbnail berlapis. Rincian: `../ENGINE_DELTA_5.6.md`. Setelah render, baca `LAPORAN_KOMPOSISI.json` di folder proyek.

**Perbaikan 5.5:** log error FFmpeg disimpan, output sementara divalidasi dengan FFprobe sebelum mengganti hasil lama, cleanup proses Chromium/decoder dijamin, diagnostik dependensi bersifat fail-fast, dan ambiguitas audio tidak lagi diabaikan.
