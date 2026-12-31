# Workflow Audit & Rebalance — Production 5.3

## Audit Production 5.2

1. Local ingest only extracted MP3; it did not create the cleaned voice file. The render mixer only preferred an externally supplied `vo_clean.wav`.
2. Claude was assigned to inspect/calculate media timestamps and Voice Marker although `voice_marker.py` already owns that deterministic work locally.
3. Local renderer generated `paket_publikasi.md` heuristically while Claude was also expected to write publication copy. This duplicated output and could produce generic metadata.
4. No formal pre-render or post-render handoff existed; users had to restate durations, timebase, marker, audio and render facts.
5. Thumbnail composition was described as a Claude responsibility but the local generator used a fixed heuristic for text-side placement; explicit layout needs to be honored.

## Corrections in 5.3

- Added local `audio_prep.py`: extract source audio to `vo_source.wav`; create conservative `vo_clean.wav` (FFmpeg afftdn) on ingest; preserve existing clean VO; write `AUDIO_PREP_REPORT.json`.
- Added profile controls `audio.prep_mode` (`off|light|standard`) and `audio.prep_noise_reduction_db`.
- Changed `audio_engine.py` to avoid filtering a supplied/prepared `vo_clean.wav` twice; only the embedded-video fallback receives a gentle high-pass.
- Added `handoff_engine.py` and CLI `handoff`: create `HMS_TO_CLAUDE.json/.md` with local media facts, audio status, transcript/word-level status and Voice Marker analysis.
- Changed final order: render → QC → post-render handoff. `HMS_RENDER_HANDOFF.json/.md` records actual FFprobe duration/resolution/fps/audio-video codec, output size and QC status, so Claude sees verified render facts.
- Removed the heuristic publication generator completely from the active engine. Laptop no longer creates publication copy; Claude is the sole author of `paket_publikasi.md`.
- Tightened `SKILL.md` to make Claude the single owner of creative composition and publication; laptop owns deterministic media processing, timestamps, rendering and QC.
- Added `1b_buat_handoff.bat` so users do not need to remember CLI details.

## Ideal division

Claude handles two decision-heavy phases: pre-production and creative direction; it returns a script and scene plan. After final render it handles the publication copy. Laptop performs two deterministic batches: pre-render media/audio preparation and post-plan render/QC. User records, transcribes externally, approves and publishes.

## Audio caveat

The default FFmpeg `afftdn` stage suppresses stationary noise conservatively. It is not speaker isolation and cannot promise removal of sudden background sounds, music, or other voices. It preserves duration/timebase and does not perform time-stretch. A stronger external `vo_clean.wav` remains supported and is never overwritten by default.

## Acceptance and limitations

- Pre-render handoff attachment list now follows the actual SRT filename and includes only files that exist.
- Existing user-provided `vo_clean.wav` is preserved. If it is older than the current video file, the audio report warns that timeline/source consistency must be checked.
- `scene_plan.json` remains at version 5.2, so existing valid projects remain readable. Workflow/runtime packaging is version 5.3.
- Default FFmpeg `afftdn` is conservative stationary-noise reduction, not AI speaker isolation. It should not be marketed as removing all sudden background sounds.
- The local render has not been claimed as a tested end-to-end Windows Core i3/8 GB render unless executed on that machine.

## Pembagian operasional yang disarankan

| Momen | Pemilik | Input | Output / keputusan |
|---|---|---|---|
| Pra-produksi | Claude | Ide/draf, tujuan, audiens | Satu naskah siap rekam + Shooting Guide |
| Ingest setelah rekaman | Laptop | `raw.mp4` | Video siap-render, `vo_source.wav`, `vo_clean.wav`, laporan, contact sheet |
| Transkripsi | Pengguna + alat transkripsi | `vo_clean.wav` | `sub.srt` + sidecar word-level jika ada |
| Penyutradaraan | Claude | Handoff JSON, naskah, SRT, contact sheet | Satu `scene_plan.json` ringkas |
| Render | Laptop | `scene_plan.json` + media | Preview → persetujuan pengguna → final MP4 + thumbnail + QC + handoff |
| Publikasi | Claude | Handoff QC PASS, naskah dan subtitle final | Satu `paket_publikasi.md` |

Untuk menjaga token dan privasi, MP4/WAV mentah tidak dikirim ke Claude dalam jalur normal. Contact sheet dan handoff faktual cukup untuk keputusan visual; cuplikan video hanya diminta saat ada detail visual spesifik yang tidak terlihat pada contact sheet.

## Uji fungsional tambahan (lingkungan audit)

- `hms_cli.py siapkan` pada video sintetis 24 detik berhasil menghasilkan video 1080×1920/30 fps, `vo_source.wav`, `vo_clean.wav`, laporan audio/media dan contact sheet.
- Audio uji diproses 48 kHz stereo; durasi sumber dan bersih sama (drift 0.000 s). File bersih yang sudah tersedia dipertahankan dan fingerprint sumber konsisten.
- Ekstraksi MP3 duplikat dihapus; ingest kedua tidak membuat file MP3.
- `HMS_TO_CLAUDE` mengidentifikasi marker uji dan KEEP range `[6.5, 15.0]` detik.
- `HMS_RENDER_HANDOFF` membaca metadata aktual via FFprobe (1080×1920, 30 fps, H.264/AAC, 48 kHz) dan diuji pada status QC PASS serta FAIL; status FAIL memberi instruksi untuk tidak mempublikasikan.
- Generator thumbnail pada video sintetis menghasilkan JPEG 1280×720 untuk layout `left`, `center`, `bottom`, dan `text_side=right`.
- Orkestrasi CLI diuji dengan renderer/QC terisolasi: urutan QC → `HMS_RENDER_HANDOFF` benar; handoff membaca hasil QC PASS/FAIL.
- Python syntax: 34 file, 0 error; unit tests 14/14; inline JS check lulus; Node check untuk `particles-engine.js` lulus.
- `hms_cli.py doctor` mengonfirmasi Python 3.13.5, FFmpeg/FFprobe 7.1.5, Node 22.16, dan dependensi Python dasar. Chromium Playwright belum terpasang pada lingkungan audit ini, sehingga browser render penuh dan MP4 final dari stage HTML/GSAP **belum diuji end-to-end**. Benchmark Core i3/RAM 8 GB di Windows juga belum dilakukan.
