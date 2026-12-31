# Hybrid Motion Studio (HMS) v5.4 — Upgrade Specification
**Arsitektur:** Auto-Discovery + Dual Creative Workflow (Single Engine, Two Modes)

---

## 1. Tujuan & Perubahan Utama (v5.3 → v5.4)
* **Fleksibilitas File (Auto-Discovery):** Menghapus kewajiban penamaan baku (`raw.mp4`, `vo_clean.wav`, dll). Engine mendeteksi file berdasarkan tipe/stream/metadata dalam satu folder proyek.
* **Eksternal Audio Prep:** Menghapus proses *denoise* dan pembuatan audio/video perantara internal. Engine langsung menggunakan *enhanced audio*, `.srt`, dan `.words.json` dari alat audio mandiri.
* **Dual Workflow:** Mendukung **Planned Production** (mulai dari naskah Claude) dan **Spontaneous Production** (mulai dari rekaman bebas) menggunakan satu *engine*, *schema*, dan *renderer* yang sama.

---

## 2. Sistem Auto-Discovery & Struktur Folder

### Struktur Folder Proyek
Satu rekaman = satu folder proyek. Penamaan bebas (kecuali pasangan `.srt` dan `.words.json` disarankan memiliki *base name* yang sama).

```text
proyek/nama-proyek/
├── IMG_4821.mp4                 # Video asli (deteksi via FFprobe video stream)
├── hasil-enhanced.wav           # Audio bersih (prioritas penanda 'enhanced')
├── transkrip-final.srt          # Subtitle valid
├── transkrip-final.words.json   # Word-level timestamp JSON valid
├── hms_project.json             # [OPSIONAL] Manual override jika ada ambiguitas kandidat
├── scene_plan.json              # Output penyutradaraan dari Claude
└── output/                      # Hasil render & QC
```

### Aturan Auto-Discovery & Override
* Cocokkan keterkaitan file berdasarkan *base name*, metadata, dan durasi.
* **Ambiguitas:** Jika ditemukan $>1$ kandidat video atau audio yang valid, sistem **dilarang memilih acak**. Tampilkan pilihan ke user atau baca `hms_project.json`:
```json
{
  "video": "IMG_4821.mp4",
  "enhanced_audio": "hasil-enhanced.wav",
  "transcript": "transkrip-final.srt",
  "words": "transkrip-final.words.json"
}
```

---

## 3. Dual Creative Workflow

### Jalur A: Planned Production (Mulai dari Claude)
1. **Claude:** Ide → Riset → Naskah → Audit → Shooting Guide.
2. **User + Alat Audio:** Rekam video → Hasilkan *Enhanced Audio* + `.srt` + `.words.json`.
3. **Laptop Engine:** Auto-Discovery → FFprobe → Validasi sinkronisasi → Voice Marker → Handoff.
4. **Claude:** Analisis transkrip → Visual direction → `scene_plan.json`.
5. **Laptop Engine:** Preview → Final Render → QC.
6. **Claude:** Paket publikasi multiplatform.

### Jalur B: Spontaneous Production (Mulai dari Rekaman)
1. **User + Alat Audio:** Rekam spontan tanpa naskah → Hasilkan *Enhanced Audio* + `.srt` + `.words.json`.
2. **Laptop Engine:** Auto-Discovery → Validasi media → Voice Marker → Handoff.
3. **Claude (4 Tahap Audit Wajib sebelum `scene_plan.json`):**
   * *Content Audit:* Pahami pesan utama, tujuan, audiens, dan alur.
   * *Narrative Assessment:* Tandai bagian kuat, pengulangan, kalimat ambigu, & klaim.
   * *Visual Storytelling:* Rancang ilustrasi, analogi, teks, dan *motion graphics*.
   * *Scene Direction:* Susun `scene_plan.json` sesuai timestamp asli.
   * *Aturan Ketat:* Rekaman asli adalah *source of truth*. Claude **tidak boleh** mengarang ulang ucapan user. Hanya boleh menyarankan koreksi typo `.srt`, pemotongan (*trim*), tambahan visual, atau *retake* jika krusial.
4. **Laptop Engine:** Preview → Final Render → QC.
5. **Claude:** Paket publikasi multiplatform.

---

## 4. Pembagian Tugas (Separation of Concerns)

| Komponen / Pemilik | Tanggung Jawab Utama |
| :--- | :--- |
| **User** | Perekaman video & persetujuan (*approval*) preview. |
| **Alat Audio Mandiri** | Pembersihan audio (*denoise/enhance*), pembuatan `.srt`, dan `.words.json`. |
| **Laptop (Engine)** | Auto-Discovery, FFprobe, deteksi Voice Marker, pemotongan/penggabungan video, compositing subtitle & FX/MG, mixing audio (volume, sample rate, limiter, BGM/SFX — **tanpa denoise ulang**), final render, render thumbnail, & QC. |
| **Claude (Director)** | Ide/naskah/shooting guide (Jalur A), audit konten spontan (Jalur B), konsep visual, pemilihan aset FX/MG/ikon/partikel, pembuatan `scene_plan.json`, konsep thumbnail, & paket publikasi. |

---

## 5. Protokol Handoff (Optimasi Token)
Hanya gunakan **3 file komunikasi utama**:
1. `HMS_TO_CLAUDE.json` *(Laptop → Claude)*: Metadata, daftar file terpilih, status sinkronisasi, hasil Voice Marker, dan info timeline.
2. `scene_plan.json` *(Claude → Laptop)*: Seluruh instruksi komposisi, *trimming*, dan penyutradaraan.
3. `HMS_RENDER_HANDOFF.json` *(Laptop → Claude)*: Hasil render, durasi akhir, thumbnail, dan status QC.

*Catatan Token:* Claude hanya menerima `HMS_TO_CLAUDE.json`, file `.srt`, dan *contact sheet* (jika ada). File `.words.json` **tetap diproses lokal di Laptop** untuk kalkulasi Voice Marker secara deterministik.

---

## 6. Aturan Teknis Kritis (Non-Negotiable)
1. **Sinkronisasi Timeline:** *Enhanced audio*, `.srt`, dan `.words.json` wajib merujuk pada timeline video asli (tidak boleh ada pemotongan *silence* atau perubahan *speed* diam-diam dari alat audio).
2. **Hierarki Sumber Waktu:**
   * `.words.json` = Acuan presisi Voice Marker (dilarang membagi rata durasi kalimat untuk menebak waktu kata; jika tidak ada, gunakan `.srt` tanpa klaim presisi).
   * `.srt` = Acuan teks & pembagian visual per kalimat.
   * `FFprobe` = Acuan mutlak durasi & metadata stream.
3. **Koordinat `scene_plan.json`:** Semua timestamp dari Claude wajib mengacu pada **timeline video asli (sebelum trimming)**. Laptop Engine yang bertugas menerjemahkan koordinat waktu tersebut ke timeline hasil gabungan (*post-trim*) dan melakukan satu kali *final encoding* tanpa video perantara.