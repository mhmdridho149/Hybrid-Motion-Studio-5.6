# Cara Render via Google Drive + GitHub Actions (Tanpa Batas 25 MB / 100 MB)

## Langkah 1: Upload Mesin Render ke GitHub (Cukup Sekali, Ukuran Hanya 2 MB)
1. Ekstrak `Hybrid-Motion-Studio-5.6-GDrive.zip` (jangan taruh video besar di dalam folder ini).
2. Buka folder `Hybrid-Motion-Studio-5.6` di **VS Code** -> buka tab **Source Control** (`Ctrl + Shift + G`) -> klik **Publish to GitHub**.

## Langkah 2: Upload Bahan Proyek ke Google Drive
1. Kumpulkan file proyek Anda dalam satu folder (misalnya `cerita-pagi` berisi rekaman `.mp4`, audio bersih `.wav`/`.mp3`, transkrip `.srt`, dan `scene_plan.json`).
2. Klik kanan folder tersebut -> **Send to -> Compressed (zipped) folder** menjadi `cerita-pagi.zip` (atau upload foldernya langsung ke Google Drive).
3. Unggah `cerita-pagi.zip` ke **Google Drive** Anda.
4. Klik kanan file di Google Drive -> **Bagikan (Share)** -> ubah akses umum menjadi **Siapa saja yang memiliki link (Anyone with the link)** -> klik **Salin link**.

## Langkah 3: Jalankan Render di GitHub
1. Buka repositori Anda di browser GitHub -> klik tab **Actions**.
2. Di menu sebelah kiri, klik **Render Hybrid Motion Studio 5.6**.
3. Klik tombol **Run workflow** di sebelah kanan:
   - **Link Google Drive:** tempel link Google Drive yang tadi disalin.
   - **Nama proyek:** ketik `cerita-pagi`.
4. Klik tombol hijau **Run workflow**, tunggu selesai (centang hijau), lalu unduh hasil video MP4 di kotak **Artifacts** paling bawah.
