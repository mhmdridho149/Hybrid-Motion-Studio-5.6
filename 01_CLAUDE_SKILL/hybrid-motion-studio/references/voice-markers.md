# Voice Marker — kendali take dari rekaman suara

## Tujuan dan sumber waktu

Voice marker membuat beberapa take bersih dari satu rekaman panjang tanpa mengedit video asli secara destruktif. Mesin membaca file subtitle sumber yang ditemukan auto-discovery (nama bebas) pada timeline asli video. Bila ada file `sub.words.json` dengan format `[{"mulai": 1.20, "selesai": 1.48, "kata": "skill"}]`, timestamp kata itu diprioritaskan setelah urutan katanya cocok dengan SRT. File `.words.json` sibling juga diterima.

Frasa hanya dikenali sebagai **dua kata berurutan**; tanda baca dan kapitalisasi tidak berpengaruh. `skil` diterima sebagai variasi transkripsi Groq.

| Perintah | Variasi yang dikenali                                                                                                                                     | Aksi                                                                              |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| Mulai    | `skill mulai`, `skill start`, `skill rekam`, `skill rec`, `skill record`, `skill ambil`, `skill take`, `skill action`, `skill aksi`                       | Awal take = akhir kata kedua + 5 detik                                            |
| Potong   | `skill potong`, `skill cut`, `skill jeda`, `skill cukup`                                                                                                  | Akhir take = awal kata pertama − 5 detik; lalu menunggu take berikutnya           |
| Selesai  | `skill selesai`, `skill berhenti`, `skill habis`, `skill tutup`, `skill stop`, `skill finish`, `skill end`, `skill done`, `skill kelar`                   | Tandai AKHIR rekaman: buang dari `awal kata pertama − 5 detik` sampai akhir video |
| Hapus    | `skill hapus`, `skill batal`, `skill batalkan`, `skill cancel`, `skill buang`, `skill ulang`, `skill ulangi`, `skill retake`, `skill redo`, `skill reset` | Batalkan take aktif; kembali menunggu mulai berikutnya                            |

`skil` diterima sebagai variasi transkripsi Groq untuk semua perintah. `skill jeda` dan `skill cukup` adalah alias potong, bukan pause/resume.

`skill jeda` adalah alias potong, bukan pause/resume. Pengenalan mensyaratkan dua token berurutan dalam transkrip dan timestamp yang tidak terbalik; frasa di dalam satu cue maupun melintasi dua cue diterima. Tidak ada batas jeda buatan di antara dua kata.

## State machine

1. **WAITING:** marker mulai membuka take. Kamera baru masuk hasil pada `end(kata_2) + 5.0s`.
2. **RECORDING:** audio/video terus direkam, tetapi hanya rentang take aktif yang sedang dipertimbangkan.
3. **CUT:** marker potong menutup take pada `start(kata_1) - 5.0s`. Jika durasi valid minimal 0,5 detik, take disimpan dan status kembali WAITING.
4. **DELETE:** marker hapus membatalkan take aktif dari marker mulai terakhir. Take yang sudah ditutup oleh potong sebelumnya tidak dihapus. Status kembali WAITING.
5. **END:** marker selesai/berhenti menandai AKHIR rekaman. Take aktif (bila ada) ditutup pada `start(kata_1) - 5.0s`; seluruh rentang dari batas itu sampai akhir video dibuang, dan semua marker setelahnya diabaikan. Bila diucapkan tanpa take aktif dan belum ada take tersimpan, engine memakai satu take implisit dari **awal rekaman** hingga batas tersebut. Status menjadi DONE.
6. **EOF:** take yang masih terbuka tanpa marker potong/selesai dibuang; peringatan ditulis di laporan.

Marker potong/hapus/selesai yang tidak semestinya (mis. potong tanpa take aktif) diabaikan dan dicatat. Marker mulai bersarang saat take masih aktif, serta marker apa pun setelah END, diabaikan. Tidak ada rentang video yang disimpan sebelum marker mulai pertama, setelah marker potong terakhir, atau pada take yang dihapus.

## Ketepatan waktu

Video final 30 fps. Batas mulai dibulatkan **ke atas** ke frame 30 fps terdekat; batas akhir dibulatkan **ke bawah**. Ini mencegah frame sebelum jeda +5 detik atau sesudah batas −5 detik ikut masuk. Jika batas sudah tepat pada frame, tidak ada pergeseran tambahan.

Urutan prioritas timestamp:

1. Sidecar word-level `.words.json` yang jumlah dan urutan katanya sama dengan token SRT.
2. SRT word-level (satu kata per cue).
3. SRT cue-level (beberapa kata dalam satu cue): semua kata dalam cue memakai batas cue tersebut. Mesin memberi peringatan; presisi intra-cue tidak dapat direkonstruksi secara jujur.

Jangan mengarang/interpolasi waktu kata dari teks SRT multi-kata. Tanpa waktu kata, cue yang melintasi batas klip dihilangkan utuh agar teks dari take yang dibuang tidak ikut tampil; peringatan dicatat. Untuk hasil paling presisi, buat subtitle word-level dari transkrip Groq atau sertakan sidecar word-level.

## Hasil dan integrasi render

- Video asli, file `.srt`, dan `scene_plan.json` tidak ditimpa.
- `sub_final.srt`: subtitle akhir tanpa frasa marker, timestamp sudah diubah ke timeline video gabungan.
- `sub_final.words.json`: sidecar word-level akhir jika timestamp kata presisi tersedia.
- `sub_voice_clean_source.srt` (+ `.words.json` bila tersedia): bahan internal pada timeline video sumber untuk renderer.
- `VOICE_MARKERS_REPORT.md` dan `.json`: daftar marker, histori state, rentang KEEP/CUT, durasi dan peringatan.

Renderer membangun rentang simpan dari marker, lalu menggunakan rentang identik untuk frame video, audio enhanced (dengan offset yang dikonfigurasi), audio fallback dari video, BGM, SFX, dan subtitle. Adegan `scene_plan` yang melintasi batas KEEP dipangkas pada batas klip; timestamp plan tetap pada timeline video asli. Pemotongan manual `scene_plan.potong` diterapkan sebagai irisan tambahan.

Jalankan `2b_cek_rencana.bat <slug>` untuk pemeriksaan awal. Perintah `python engine/scripts/hms_cli.py marker <slug>` membuat laporan dan subtitle bersih tanpa render. Preview/final juga menjalankan analisis otomatis.

## Aturan fail-safe

- Jika marker terdeteksi tetapi tidak ada take mulai–potong yang valid, proses berhenti dan sumber tidak diubah.
- Jika seluruh marker berada di luar durasi video, proses berhenti.
- Jika rentang KEEP tidak bersisa setelah potongan manual, proses berhenti.
- File asli selalu dipertahankan. Periksa `VOICE_MARKERS_REPORT.md` sebelum final jika timestamp transkripsi tidak meyakinkan.
