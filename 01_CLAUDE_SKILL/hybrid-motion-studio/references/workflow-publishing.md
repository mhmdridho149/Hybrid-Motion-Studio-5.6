# Workflow Publikasi Multiplatform — Claude sebagai Pemilik Tunggal

`paket_publikasi.md` dibuat oleh Claude setelah render final lolos QC. Mesin laptop **tidak** menghasilkan judul, hook, caption, keyword, hashtag, atau pinned comment otomatis.

## Input wajib

- `HMS_RENDER_HANDOFF.json` dengan `render.qc_status = PASS`.
- `naskah_final.md` sebagai sumber utama substansi dan klaim.
- Subtitle akhir: `sub_final.srt` bila Voice Marker aktif; selain itu `sub.srt`.
- `scene_plan.json` untuk memahami keputusan kreatif dan aset.
- Catatan lisensi BGM/SFX bila terdapat aset pihak ketiga.

Jangan membuat paket publikasi apabila QC `FAIL` atau `NOT_RUN`. Minta pengguna menyelesaikan masalah QC terlebih dahulu. Jangan menganggap render ada berarti render telah disetujui.

## Struktur keluaran

Buat satu file `paket_publikasi.md` yang berisi:

1. Tiga opsi judul/hook yang kuat, relevan, dan jujur.
2. YouTube Shorts: judul, deskripsi, keyword/tags, hashtag, pinned comment.
3. YouTube Long: judul, deskripsi SEO/storytelling, tags, timestamp/chapters hanya bila durasi dan isi mendukung, pinned comment.
4. Facebook Reels: caption, opening hook, hashtag, pinned comment.
5. Instagram Reels: caption ringkas, CTA wajar, hashtag relevan.
6. TikTok: caption, hook, hashtag, pinned comment bila sesuai.
7. Catatan atribusi/lisensi media yang harus dicantumkan.

## Aturan editorial

- Gunakan narasi dan subtitle final sebagai sumber kebenaran. Jangan mempromosikan kalimat yang terpotong oleh Voice Marker.
- Durasi, resolusi, dan status output harus diambil dari `HMS_RENDER_HANDOFF.json`, bukan diperkirakan.
- Jangan menjanjikan CTR, viralitas, hasil finansial, atau dampak yang tidak dapat dibuktikan.
- Jangan menambah fakta, angka, kutipan, dalil, sumber, atau testimoni yang tidak ada/terverifikasi.
- Sesuaikan karakter tiap platform tanpa mengubah pesan inti.
- Riset tren, kebijakan, batas karakter, atau kata kunci terkini hanya bila dibutuhkan; bedakan tren terverifikasi dari rekomendasi kreatif.
- Minta persetujuan pengguna sebelum menganggap paket siap dipublikasikan.

## Prinsip efisiensi

Jangan meminta pengguna mengirim ulang MP4, WAV, atau seluruh pustaka aset. Handoff JSON, naskah final, subtitle final, scene plan, dan catatan lisensi biasanya cukup. Minta contact sheet atau cuplikan hanya bila keputusan kreatif/thumbnail memerlukannya.
