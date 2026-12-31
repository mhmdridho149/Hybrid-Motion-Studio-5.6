# QC dan pemulihan lokal

`QC_REPORT.txt` ditulis setelah render final. `FAIL` berarti hasil belum lolos; `WARN` perlu ditonton/ditinjau manual.

| Gejala                                              | Langkah pemeriksaan                                                                                                                                                                 |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ffmpeg` / `ffprobe` tidak ditemukan                | Pasang FFmpeg, tambahkan folder `bin` ke PATH, buka terminal baru                                                                                                                   |
| Chromium/Playwright gagal                           | Jalankan ulang `python -m playwright install chromium`                                                                                                                              |
| `scene_plan` tidak valid                            | Jalankan `2b_cek_rencana.bat`; perbaiki field/baris yang disebut                                                                                                                    |
| Voice marker terdeteksi tetapi tidak ada klip valid | Pastikan urutan `skill mulai` → `skill potong` → (opsional) `skill selesai`; `skill hapus` hanya membatalkan take aktif; pastikan setiap take cukup panjang setelah margin 5 detik  |
| Voice marker timestamp meleset                      | Pastikan SRT memakai timeline `raw.mp4`; gunakan SRT satu kata per cue atau sidecar `.words.json` yang sejajar tokennya                                                             |
| Subtitle akhir kehilangan satu cue                  | Pada SRT multi-kata per cue, cue yang melintasi batas KEEP sengaja dihilangkan bila tidak tersedia timestamp per kata; gunakan word-level agar kata valid tetap dapat dipertahankan |
| durasi video dan scene plan berbeda                 | Pastikan video asli, file SRT, dan `DURASI.txt` berasal dari rekaman yang sama                                                                                                      |
| vokal tidak sinkron                                 | Periksa `AUDIO_SYNC_REPORT.json`; cocokkan audio enhanced dengan video; cek `audio.vo_clean_offset`                                                                                 |
| hasil tanpa subtitle                                | Pastikan file `.srt` ada di folder proyek (nama bebas; jalankan `hms_cli.py discover <slug>`)                                                                                       |
| matting tidak tersedia                              | Pastikan dependensi/model opsional ada (MODNet `modnet.onnx`/onnxruntime, atau fallback rembg U²-NetP); atau pindahkan teks ke `floating_card`/`split_screen`                       |
| render kehabisan RAM                                | Tutup aplikasi, nonaktifkan matting, kurangi SVG/partikel, pilih preset `fast` atau pratinjau                                                                                       |
| SVG/GSAP ditolak                                    | Periksa elemen/atribut, selector class/ID, properti tween, dan tautan luar                                                                                                          |
| output sebelumnya hilang/tidak lengkap              | Render memakai file sementara; periksa ruang disk dan pesan FFmpeg sebelum mencoba ulang                                                                                            |

Render dilakukan lokal. Tidak ada ketergantungan akun, kuota, dataset, atau launcher Kaggle.
