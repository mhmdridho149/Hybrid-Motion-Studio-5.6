# Engine Delta 5.5 → 5.6

Engine = **Final Render Executor**: merender nilai di `scene_plan.json` apa adanya. Auto-director hanya fallback untuk field kosong.

## Kapan perilaku baru aktif

Hanya bila `version` = `"5.6"` atau adegan memakai field 5.6. Rencana 5.4 dirender **identik piksel** dengan 5.5 pada 24 frame sampel, dengan matting mati maupun rembg.

Pengecualian yang juga berlaku untuk rencana lama:

- `matting.engine: "modnet"` kini punya cadangan; adegan yang dulu diam-diam tanpa cutout sekarang bisa mendapat cutout.
- `volume_sfx` default 1.0 → 1.35, SFX dinormalisasi, BGM diredam di bawah SFX. `profil.json` yang menulis `volume_sfx` sendiri mempertahankan nilainya.
- `--matte` di CLI kini mengalahkan `matting.engine`.
- Param daftar MG kini diterima validator.

## Per berkas

| Berkas | Perubahan |
|---|---|
| `scene_plan.schema.json` | `subjek_pos`, `zona_teks`, `clearance`, `transisi_durasi`, `subjek`, `lapisan`, `teks_anim`, `bingkai_video`, `thumb.varian`, komposisi `video_frame`, +5 transisi, +4 FX, +6 MG, `versi` s.d. 6 |
| `rencana.py` | konstanta katalog, validasi 5.6, peringatan (> 6 kata, pembicara dobel, SFX tak dikenal) |
| `visual_director.py` | fallback; default 5.6 hanya untuk rencana 5.6/`video_frame` |
| `komposisi.py` (baru) | keyframe subjek, efek tepi, mutu mask, bingkai video, peta penghalang |
| `web_renderer.py` | gerak subjek, anti-tabrakan, cabang bingkai, urutan lapisan, sinkron kata |
| `stage_template.html` | lapisan z, kinetic typography, 6 MG baru, transisi |
| `background_engine.py` | `parallax-grid`, `mesh-glow`, `aurora-flow`, `liquid-mesh` |
| `render_job.py` | matting selektif, `LAPORAN_KOMPOSISI.json`, log FFmpeg, promosi atomik |
| `hms_cli.py` | `cek` menjalankan perkiraan tata letak; pratinjau memakai matting bila perlu |
| `matte_engine.py` | rantai cadangan untuk `modnet` |
| `voice_marker.py` | waktu lokal keyframe pada adegan terpotong |
| `srt_to_ass.py` | posisi subtitle split screen (5.6) |
| `audio_engine.py`, `konfig.py` | `volume_sfx` 1.35, `sfx_gain` 0.45, `sfx_puncak` 0.5, `duck_sfx` 0.25 |
| `sfx_mapper.py`, `sfx_synth.py` | SFX transisi baru; `riser_soft`, `whoosh_deep`, `chime_rise` |
| `thumbnail_engine.py` | varian `berlapis` dan `bingkai` |
| `handoff_engine.py` | workflow 5.6; `.words.json` tetap di laptop |
| `engine/tests/test_komposisi_56.py` (baru) | 17 tes |

## Anti-tabrakan

1. Area subjek = gabungan matte pada beberapa keyframe, diperlebar `clearance`, dipetakan ke grid 20 px.
2. Teks/MG depan dipindah dan/atau diperkecil sekali per adegan; teks di belakang badan boleh tertutup sebagian (peringatan bila > 35%).
3. Bila saat berjalan subjek tetap menabrak, elemen diturunkan ke belakang subjek.
4. Bila tidak ada ruang, engine memilih tumpang terkecil dan **melaporkannya**. Ini bukan jaminan mutlak: baca `LAPORAN_KOMPOSISI.json`.
5. Tanpa matting, posisi subjek hanya perkiraan dari `subjek_pos`.

Tidak tercakup: subtitle dan `custom_visual` berdiri sendiri.

## Terverifikasi vs belum

- Terverifikasi (Linux, sintetis): 40 tes unit; `check_stage_js.py`; render penuh + QC LOLOS; `cek` dan pratinjau lewat `hms_cli.py`; jalur FFmpeg gagal.
- Belum: Windows dan berkas `.bat`, MODNet, NVENC, manusia asli, penilaian audio oleh telinga.
- Versi pustaka di mesin uji berbeda dari pin, mis. Playwright 1.63.0 (pin 1.66.1). MODNet tidak bisa diunduh di mesin uji, sehingga rantai cadangan jatuh ke rembg.
