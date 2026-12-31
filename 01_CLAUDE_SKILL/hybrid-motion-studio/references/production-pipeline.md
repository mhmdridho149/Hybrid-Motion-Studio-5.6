# Production Pipeline dan Scene Plan 5.6

Kontrak `scene_plan` 5.6 (aditif, kompatibel 5.4) berlaku untuk kedua jalur (Planned & Spontaneous). Seluruh timestamp mengacu pada **timeline video asli**; laptop membangun timeline runtime dari rentang KEEP.

## Manifest skeleton

```json
{
  "versi": 6,
  "version": "5.6",
  "slug": "nama-proyek",
  "pilar": "Edukasi",
  "humor_mode": "mati",
  "durasi": 45.0,
  "tema": "edukasi",
  "kata_kunci": ["topik", "pesan inti"],
  "potong": [],
  "musik": "warm-story-track.wav",
  "benih": 24,
  "matting": {"enabled": true, "engine": "modnet", "model": "u2netp", "max_width": 576, "sample_every": 5, "edge_feather": 1.2, "background": "mesh-glow"},
  "particles": "ambient-dust",
  "adegan": [
    {"id": 1, "mulai": 0, "selesai": 4.5, "komposisi": "aroll", "mode_visual": "A", "judul": "Hook singkat", "particles": "digital-pulse", "particle_density": 0.30,
     "fx": [{"id": "FX_PUNCH_IN", "params": {"amount": 0.06, "decay": 0.55}}],
     "mg": [{"id": "MG_HOOK_BANNER", "params": {"text": "SATU PERTANYAAN"}}],
     "zona_teks": "atas", "subjek_pos": "tengah", "lapisan": {"mode_video": "asli"},
     "sfx": [{"name": "pop_card", "at": 0.15, "volume": 0.5}]}
  ],
  "thumb": {"detik": 1.0, "teks": "PESAN UTAMA", "layout": "left"}
}
```

Ini hanya skeleton: waktu adegan, materi, musik, dan komponen harus disesuaikan dengan SRT/audio sungguhan. Jangan salin durasi contoh sebagai fakta.

## Alur field 5.6

| Tahap | Claude menulis | Laptop mengeksekusi |
| --- | --- | --- |
| Tata letak | `zona_teks`, `subjek_pos`, `clearance`, koordinat | anti-tabrakan + `LAPORAN_KOMPOSISI.json` |
| Gerak | `subjek`, `bingkai_video`, `teks_anim` | matte, keyframe, kompositor |
| Lapisan | `lapisan`, `mg`, `fx` | urutan L1–L5 |
| Rasa | `transisi`, `transisi_durasi`, `sfx` | render, mix |

Contoh lengkap: `contoh/scene_plan.contoh.json` (5.6) dan `contoh/scene_plan.contoh_5.4.json` (lama, tetap valid).

Urutan kerja: tulis plan → `cek_plan.py` → `2b_cek_rencana.bat` → pratinjau → baca `LAPORAN_KOMPOSISI.json` → perbaiki → render.

## Durasi dan scene map

- `durasi` harus cocok dengan video asli (dinormalkan) dan seluruh cue subtitle.
- Adegan tidak boleh tumpang tindih, rentang waktu harus dalam batas durasi, minimal 0.5 detik dan maksimal 15 detik per scene.
- Pakai rentang waktu narasi; jangan membuat scene kosong hanya untuk memenuhi jumlah.
- Hindari satu komposisi berulang lebih dari 2 scene berturut-turut kecuali ada alasan naratif.
- Saat voice marker aktif, seluruh timestamp tetap di timeline sumber; renderer membentuk rencana runtime dari KEEP intervals.

## Mode map

- `aroll`, `floating_card`, `depth_sandwich`, `video_frame` → default A
- `split_screen` → default C
- `diorama_25d`, `paper_collage`, `kinetic_typo` → default B
- `mode_visual` eksplisit A/B/C mengesampingkan default.

## Data honesty

Setiap angka statistik harus memiliki `sumber`; bila tidak tersedia, ganti dengan visual kualitatif. Jangan memalsukan screenshot, chat, kutipan, atau UI aplikasi nyata. Label rekonstruksi/ilustrasi bila mockup dapat disalahartikan sebagai bukti.

## Validator

Jalankan `python scripts/cek_plan.py scene_plan.json [folder-proyek]`. Validator memeriksa skema, timing, mode, particle density, FX/MG, SFX, SVG/GSAP, file gambar, struktur matting, serta field 5.6 (rentang, keyframe, pertentangan `mode_video`, zona aman bingkai). Hasil mekanis bukan pengganti audit artistik dan akurasi konten.

## Dual workflow

- **Jalur A (Planned):** naskah final disetujui → scene plan mengikuti narasi.
- **Jalur B (Spontaneous):** rekaman asli adalah source of truth → audit 4 tahap (`references/audit-spontan.md`) sebelum scene plan. Dilarang mengarang ulang ucapan pengguna.

Media dideteksi otomatis (nama file bebas) dengan audio disiapkan eksternal; lihat `references/auto-discovery.md`.
