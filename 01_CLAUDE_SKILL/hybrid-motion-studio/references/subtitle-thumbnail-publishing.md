# Kinetic Subtitle, Clean Trim, Thumbnail, dan Handoff

## Kinetic subtitle

Laptop mengubah SRT menjadi ASS dan me-render subtitle dengan FFmpeg. Jika word-level tersedia melalui SRT satu kata per cue atau `sub_final.words.json`, kata aktif mendapat perubahan warna/skala sesuai timestamp. Jika hanya cue multi-kata, engine membuat kelompok pendek dan tidak mengarang timestamp per kata.

Safe zone default berada pada area tengah bawah, di atas kontrol UI platform. Periksa preview dan `periksaZona()`. Hindari subtitle menutupi mata, mulut, tangan bermakna, atau teks penting dalam B-roll. Gunakan frasa pendek, 1–2 baris, dan ukuran proporsional.

## Clean trimming dan frame lock

Laptop menghitung KEEP intervals dari Voice Marker pada timeline sumber. Renderer hanya mengirim frame dalam rentang KEEP; output frame count ditentukan eksplisit. Batas marker dibulatkan ke dalam pada grid 30 fps. Audio final diselaraskan ke 48 kHz dengan 1600 sampel per frame. Frame terakhir tidak diduplikasi untuk menambal EOF; jika sumber lebih pendek dari target, render dihentikan dengan error.

BGM/SFX mengikuti timeline hasil gabungan. Subtitle dipangkas dan retimed ke timeline output. Video asli, file `.srt`, dan `scene_plan.json` tidak ditimpa. Timestamp Voice Marker dihitung satu kali oleh laptop; Claude tidak menghitung ulang.

## Smart thumbnail

Laptop merender brief thumbnail yang ditentukan Claude melalui bagian `thumb` pada `scene_plan.json` (varian `klasik|berlapis|bingkai`, lihat `thumbnail.md`). `thumbnail_engine.py` menghasilkan `thumbnail.jpg` 1280×720. Bila matting diaktifkan dan tersedia (MODNet ONNX default; fallback rembg U²-NetP), thumbnail dapat memakai cutout, rim glow, dan sharpening halus; bila tidak, ia memakai fallback dari frame/latar. Deteksi wajah membantu penempatan, sementara `thumb.layout` memilih jangkar `left|center|bottom`; `thumb.text_side` (`left|right|auto`) mengesampingkan deteksi wajah bila diberikan.

Aturan kreatif:

- Teks 2–5 kata; besar, kontras, jujur terhadap isi.
- Wajah, mata, mulut, dan ekspresi tidak tertutup.
- Jangan gunakan ekspresi/visual palsu yang mengubah konteks.
- Layout kiri/kanan mengikuti ruang kosong aktual, bukan aturan kaku.

## Frame pertama

Detik 0 harus sudah bermakna: subjek terlihat, headline terbaca, tanpa layar kosong. Hindari memulai adegan pertama dengan `dissolve_soft`, `morph`, atau animasi teks yang panjang.

## Checklist mutu publikasi

| Periksa | Lulus bila |
| --- | --- |
| Keterbacaan | semua teks terbaca di layar ponsel tanpa zoom; tidak ada yang bertumpuk |
| Zona aman | tidak ada teks/UI di luar x 65–907, y 269–1440 |
| Subjek | mata dan mulut tidak tertutup; tepi cutout bersih |
| Palet | aksen konsisten dari video sampai thumbnail |
| Audio | VO jelas, SFX terdengar tanpa menutupi kata, QC loudness PASS |
| Laporan | `LAPORAN_KOMPOSISI.json` tidak memuat PERINGATAN yang dibiarkan |

## Handoff pasca-render

Setelah MP4 selesai dan QC dijalankan, CLI menulis `HMS_RENDER_HANDOFF.json/.md`. Handoff memuat metadata aktual dari FFprobe, status QC, subtitle, thumbnail, BGM/lisensi, dan daftar file yang dibutuhkan untuk publikasi.

Laptop tidak membuat `paket_publikasi.md`. Jika `render.qc_status` bukan `PASS`, Claude harus membantu diagnosis atau meminta render ulang; jangan membuat copy yang mengesankan video siap tayang. Jika QC `PASS`, Claude membuat paket publikasi berdasarkan naskah final, subtitle akhir, scene plan, dan fakta render. Lihat `workflow-publishing.md`.
