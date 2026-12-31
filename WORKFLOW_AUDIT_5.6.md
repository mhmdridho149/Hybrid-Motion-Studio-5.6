# Audit Alur Kerja — Hybrid Motion Studio 5.6

Ruang lingkup: skill, engine, dan dokumen paket 5.5 → 5.6.

**Cara membaca.** Kolom **Bukti**: `Uji` = dijalankan/dibandingkan; `Kode` = terlihat dari membaca kode, belum direproduksi; `Saran` = perbaikan rancangan, bukan cacat terbukti. Kolom **Status**: `Selesai` = sudah diubah di 5.6; `Terbuka` = baru diusulkan. Berkas engine ada di `02_LOCAL_RENDER_ENGINE/engine/scripts/` kecuali disebut lain.

**Batas uji.** Linux, rekaman sintetis 12 detik (bukan manusia asli), matting rembg U2-NetP. Windows, model MODNet, NVENC, dan GPU **tidak** diuji.

## 1. Ingest / Discovery

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 1.1 | `.words.json` hanya dibaca bila namanya `<nama-srt>.words.json`; discovery juga menerima nama lain dan `hms_project.json` | sinkron kata diam-diam turun ke tingkat cue | pakai `found["words"]` di `render_job.py`, `voice_marker.py`, `srt_to_ass.py` | Kode | Terbuka |
| 1.2 | `_siap.mp4` lama tetap dipakai bila sumber diganti tanpa menjalankan `siapkan` (atau file pengganti bertanggal lebih tua) | render memakai rekaman lama | simpan ukuran + waktu sumber di `MEDIA_REPORT.json`, bandingkan saat `cek`/render (`hms_cli.py`, `render_job.py`) | Kode | Terbuka |
| 1.3 | Override `hms_project.json` saat tidak ada kandidat terdeteksi diperiksa relatif ke direktori kerja, bukan folder proyek | override sah bisa dianggap hilang | gabungkan dengan `folder` (`media_discovery.py`) | Kode | Terbuka |

Sudah baik: kandidat ganda menghentikan proses dengan daftar pilihan; tidak ada pemilihan acak; grid frame `<slug>_kandidat_thumb.jpg` ikut ke handoff.

## 2. Audio & Sinkronisasi

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 2.1 | Selisih durasi > 1,5 frame hanya memberi peringatan; render tetap berjalan | suara dipotong/diisi hening tanpa disadari | hentikan render kecuali `vo_clean_offset` diisi (`render_job.py`) | Kode | Terbuka |
| 2.2 | Sinkron diukur dari durasi saja | audio bergeser tetapi sama panjang lolos | korelasi selubung audio tertanam vs enhanced (`audio_sync.py`) | Saran | Terbuka |
| 2.3 | SFX dicampur setelah ducking BGM, tanpa ruang untuk SFX | SFX tenggelam | normalisasi puncak per SFX, redam BGM di bawah SFX, soft-clip (`audio_engine.py`, `konfig.py`) | Uji | Selesai |

Sudah baik: tanpa denoise internal; `AUDIO_SYNC_REPORT.json` ditulis. Keseimbangan SFX baru lolos ukuran (−13,9 LUFS; true peak −5,8 dBTP) tetapi **belum dinilai dengan telinga**.

## 3. Voice Marker & Timeline

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 3.1 | Adegan yang terpotong rentang KEEP akan memulai ulang keyframe subjek/bingkai | gerak melompat | geser waktu lokal (`voice_marker.py`) | Uji | Selesai |
| 3.2 | `sub_final.srt` dan `VOICE_MARKERS_REPORT.*` dari render lama tidak dihapus bila transkrip baru tanpa marker | handoff pasca-render bisa memakai subtitle basi | hapus/ganti nama turunan bila `has_markers` salah (`voice_marker.py`) | Kode | Terbuka |
| 3.3 | QC dan handoff mendahulukan `sub.srt`/`<slug>.srt`, render memakai hasil discovery | dengan `hms_project.json`, QC bisa memakai SRT berbeda | satu fungsi pemilih SRT (`qc_engine.py`, `handoff_engine.py`) | Kode | Terbuka |
| 3.4 | SRT per cue: cue yang melintasi batas klip dibuang seluruhnya | subtitle hilang (ada peringatan) | anjurkan `.words.json` di `PANDUAN_LAPTOP.md` | Kode | Terbuka |

Sudah baik: semua waktu tetap pada timeline video asli; tidak ada video perantara untuk pemotongan.

## 4. Handoff Pra-render

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 4.1 | `.words.json` dilampirkan; tugas menyebut kontrak v5.2 | token boros; kontrak salah | keluarkan dari lampiran; tulis 5.6 (`handoff_engine.py`) | Uji | Selesai |
| 4.2 | `AUDIO_SYNC_REPORT.json` dan `MEDIA_REPORT.json` dilampirkan padahal isinya sudah ada di `HMS_TO_CLAUDE.json` | token ganda | keluarkan dari `claude_input_files` (`handoff_engine.py`) | Kode | Terbuka |
| 4.3 | Claude menebak posisi subjek dari contact sheet | `subjek_pos` bisa meleset | kirim bbox subjek per sampel dari matte di handoff (`handoff_engine.py`) | Saran | Terbuka |

## 5. Penyutradaraan (Claude)

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 5.1 | Kontrak tidak punya koordinat teks, gerak subjek, bingkai | tata letak diserahkan ke heuristik engine | field aditif 5.6 (`scene_plan.schema.json`, `rencana.py`, referensi skill) | Uji | Selesai |
| 5.2 | Director mengisi default seperti pengarah utama | niat editorial tertimpa | hanya fallback (`setdefault`) (`visual_director.py`) | Uji | Selesai |
| 5.3 | Param daftar yang didokumentasikan (`MG_TICKER`, `MG_CHECKLIST`, `MG_ARROW_FLOW`, `MG_KEYWORD_PILL`, `MG_TIMELINE_STRIP`) ditolak validator | rencana sah gagal | izinkan daftar (`rencana.py`) | Uji | Selesai |
| 5.4 | Contoh `bingkai_video` di spesifikasi tugas (x 0.08, w 0.84) melewati zona aman kanan | contoh memicu peringatan | pakai x 0.07, w 0.77 (`video-frame.md`) | Uji | Selesai |
| 5.5 | `MG_STAT_COUNTER`/`MG_PROGRESS` tidak mewajibkan `sumber` | angka tanpa sumber bisa tayang | peringatan bila kosong (`rencana.py`) | Kode | Terbuka |

Kompatibilitas: contoh 5.4 lama lolos tanpa diubah.

## 6. Pratinjau

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 6.1 | `2c_pratinjau.bat` memaksa `matte="tanpa"` | pratinjau adegan cutout berbeda dari hasil final | biarkan mengikuti rencana (`hms_cli.py`, `render_job.py`) | Uji | Selesai |
| 6.2 | `2b_cek_rencana.bat` tidak menjalankan cek zona aman; toleransi durasi 1 detik (render: 1,5 frame) | lolos cek, gagal/meleset saat render | jalankan perkiraan tata letak; samakan toleransi (`hms_cli.py`) | Uji | Selesai |
| 6.3 | Pratinjau tetap merender panggung 1080×1920 lalu mengecilkan | lambat (±70–90 dtk per 12 dtk video di mesin uji) | render setengah skala/lompati frame (`web_renderer.py`) | Saran | Terbuka |
| 6.4 | Tidak ada `.bat` untuk satu frame komposisi (`2_cek_frame` hanya grid rekaman) | diagnosis visual harus merender video | ekspos `--pratinjau <detik>` (`hms_cli.py`) | Kode | Terbuka |

Kewajiban pratinjau: `4_render_satu_klik.bat` menanyakan persetujuan, tetapi `3_render.bat` bisa merender langsung. Ini aturan kerja, bukan dipaksakan engine.

## 7. Render

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 7.1 | Banner, kartu kaca, teks raksasa saling menimpa; tanpa matte teks menutup wajah | A1/A4 | penempatan anti-tabrakan + urutan lapisan (`web_renderer.py`, `stage_template.html`) | Uji | Selesai (rencana 5.6) |
| 7.2 | Dengan matting, semua adegan Mode A kehilangan latar asli | rekaman terasa "ditempel" | `lapisan.mode_video: asli` default rencana 5.6 (`web_renderer.py`) | Uji | Selesai (rencana 5.6) |
| 7.3 | `engine: "modnet"` eksplisit tidak punya cadangan | cutout diam-diam tidak ada | rantai cadangan (`matte_engine.py`) | Kode | Selesai |
| 7.4 | `--matte` di CLI kalah oleh `matting.engine` rencana | tidak bisa memaksa mesin | CLI menang (`render_job.py`) | Kode | Selesai |
| 7.5 | Teks campuran yang dianimasikan GSAP bisa bertukar urutan/spasi hilang | "SATULANGKAH" | spasi sebagai elemen (`stage_template.html`) | Uji | Selesai |
| 7.6 | Subtitle split screen menutup wajah pembicara | wajah tertutup | pindah ke atas panel pembicara (`srt_to_ass.py`) | Uji | Selesai (5.6) |
| 7.7 | Subtitle tidak ikut perhitungan anti-tabrakan | bisa menimpa MG di bagian bawah | jadikan pita subtitle sebagai penghalang (`web_renderer.py`) | Saran | Terbuka |
| 7.8 | `custom_visual` berdiri sendiri tidak digeser anti-tabrakan | bisa menutup subjek | bungkus seperti MG (`stage_template.html`) | Kode | Terbuka |
| 7.9 | Transisi menganimasikan lapisan overlay, bukan crossfade video | `dissolve_soft`/`morph` terasa halus hanya di grafis | transisi frame di kompositor (`web_renderer.py`) | Kode | Terbuka |

Hemat capture: matting hanya dijalankan bila diperlukan dan disampel 1 dari 5 frame.

## 8. QC & Pemulihan

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 8.1 | `ffmpeg.stderr.log` ditulis di folder sementara lalu terhapus; bila FFmpeg mati di tengah render, detailnya hilang | tidak bisa didiagnosis | salin ke folder proyek dan tampilkan di pesan (`render_job.py`) | Uji (encoder sengaja digagalkan) | Selesai |
| 8.2 | Hasil dipindah dengan `shutil.move`, bukan staging di folder tujuan | berkas final bisa setengah tersalin antar-drive | `.tmp` di tujuan + `os.replace` (`render_job.py`) | Kode | Selesai |
| 8.3 | QC tidak memeriksa komposisi (tabrakan, keterbacaan) | cacat tata letak lolos QC teknis | `WARN` dari `LAPORAN_KOMPOSISI.json` (`qc_engine.py`) | Saran | Terbuka |

Cakupan QC: stream, resolusi, fps, codec, durasi, frame hitam/beku, loudness, true peak. Tes: 40 tes unit (23 lama + 17 baru). Fail-fast dependensi ada di `doctor`.

## 9. Thumbnail & Publikasi

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 9.1 | Teks thumbnail menimpa wajah pada uji | thumbnail lemah | varian `berlapis` dan `bingkai` (`thumbnail_engine.py`); `klasik` tidak diubah | Uji | Selesai (opsional) |
| 9.2 | Belum ada daftar periksa publikasi dan aturan frame pertama | paket tidak konsisten | tambah di `subtitle-thumbnail-publishing.md` | — | Selesai |

Pemilik copy tetap Claude; engine tidak menulis judul/caption/hashtag.

## 10. Lintas Alur

| # | Gejala | Dampak | Usulan (berkas) | Bukti | Status |
|---|---|---|---|---|---|
| 10.1 | Skrip ganda skill vs engine harus disalin manual | mudah menyimpang | tes unit yang membandingkan isi kedua folder (`engine/tests/`) | Uji (saat ini identik) | Terbuka |
| 10.2 | Versi tidak seragam (`package.json` 5.2.0, `doctor` 5.4, handoff 5.2) | dukungan membingungkan | samakan ke 5.6 | Uji | Selesai |
| 10.3 | Dokumen skill menyebut folder `output/`; engine menulis `hasil_<slug>.mp4` di folder proyek | pengguna mencari di tempat salah | perbaiki `SKILL.md` | Kode | Selesai |
| 10.4 | Peran engine sebagai pengarah tidak tegas | keputusan kreatif terbagi | "Final Render Executor" + tabel fallback (`SKILL.md`, `workflow-division.md`) | — | Selesai |
| 10.5 | Judul `audio-prep-local.md` dan `auto-discovery.md` masih "(v5.4)" | kosmetik | isi masih berlaku; ganti saat disentuh | Kode | Terbuka |

## Daftar periksa sebelum produksi di laptop

1. `doctor.bat` lulus; `0b_pasang_matting.bat` bila memakai cutout.
2. `2b_cek_rencana.bat` tanpa PERINGATAN yang tidak dipahami.
3. `2c_pratinjau.bat`, lalu periksa wajah, teks, subtitle, gerak.
4. Baca `LAPORAN_KOMPOSISI.json`.
5. Render final, lalu `QC_REPORT.txt` harus LOLOS.

## Prioritas lanjutan

2.1 (hentikan render saat audio tidak sinkron), 1.1 (sidecar kata), 3.3 (satu pemilih SRT), 3.2 (turunan basi), 10.1 (tes cermin).
