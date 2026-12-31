# Audit Jalur B — Spontaneous Production

Jalur B dipakai ketika pengguna merekam **tanpa naskah** lebih dulu. Claude tidak
menulis naskah baru; ia **mengaudit rekaman yang ada** dan menyutradarainya.

## Aturan ketat

- **Rekaman asli adalah source of truth.** Ucapan pengguna tidak boleh dikarang ulang
  atau "diperbaiki" secara substansi.
- Claude **hanya boleh** menyarankan: koreksi typo `.srt` yang jelas, pemotongan (trim)
  bagian yang gagal/berulang, penambahan visual, atau retake bila benar-benar krusial.
- Bila menyarankan trim/retake, jelaskan alasannya di `catatan_audit.md`. Trim dijalankan
  lewat Voice Marker (`skill mulai`/`skill potong`/`skill selesai`/`skill hapus`) atau `scene_plan.potong`,
  bukan dengan menulis ulang `.srt`.

## Empat tahap audit (wajib, berurutan)

### 1. Content Audit

- Tentukan pesan utama, tujuan, audiens, dan alur yang benar-benar tersampaikan.
- Catat segmen yang tidak mendukung pesan atau keluar dari topik.

### 2. Narrative Assessment

- Tandai bagian kuat (hook alami, kalimat berkesan), pengulangan, kalimat ambigu, dan klaim
  yang perlu verifikasi/ditandai.
- Jangan menambah fakta, angka, dalil, atau sumber yang tidak diucapkan.

### 3. Visual Storytelling

- Rancang ilustrasi, analogi, teks layar, dan motion graphics yang memperkuat ucapan asli.
- Gunakan katalog FX/MG/partikel; jangan menulis ulang pustaka.

### 4. Scene Direction

- Susun `scene_plan.json` (version 5.6) dengan timestamp pada **timeline video asli**.
- Letakkan adegan hanya pada rentang KEEP dari handoff bila Voice Marker aktif.

## Keluaran

- `catatan_audit.md` — ringkasan 4 tahap, segmen kuat/lemah, saran trim/retake, dan
  catatan klaim. Ini artefak editorial, bukan naskah baru.
- `scene_plan.json` — rencana penyutradaraan final.

## Yang tidak dilakukan

- Tidak menulis `naskah_final.md` pengganti.
- Tidak menyalin ulang atau mengaudit timestamp per kata secara manual.
- Tidak menghitung ulang Voice Marker, durasi, atau LUFS (itu wewenang laptop).
