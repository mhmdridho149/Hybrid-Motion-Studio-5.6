# Ringkasan Pembaruan 5.6

| Temuan | Tindakan | Berkas utama |
|---|---|---|
| A1 Tata letak tidak presisi | grid 9 titik, zona aman, koordinat eksplisit per adegan | `komposisi-grid.md`, `rencana.py`, `web_renderer.py` |
| A2 Subjek statis | keyframe geser/zoom/pop, rim glow | `subjek-dinamis.md`, `komposisi.py` |
| A3 Animasi kaku | kinetic typography, 5 transisi, latar bergerak | `kinetic-typography.md`, `transisi-adaptif.md`, `stage_template.html` |
| A4 Subjek dan teks bertabrakan | lapisan L1–L5 + anti-tabrakan dari matte | `z-space-and-modes.md`, `web_renderer.py` |
| A5 Peran engine kabur | Final Render Executor; heuristik = fallback | `SKILL.md`, `workflow-division.md`, `visual_director.py` |
| A6 Audit alur | 10 area, temuan terverifikasi dipisah dari saran | `WORKFLOW_AUDIT_5.6.md` |
| A7 Bingkai video dinamis | komposisi `video_frame` + `bingkai_video` | `video-frame.md`, `komposisi.py` |

## Versi dan kompatibilitas

- Skill dan engine **5.6**; kontrak `scene_plan.json` 5.6, aditif atas 5.4.
- Rencana 3.x–5.4 tetap dimuat. Rencana 5.6 butuh engine 5.6 (engine 5.5 akan menolaknya).
- Perbedaan yang terasa pada rencana lama ada di `ENGINE_DELTA_5.6.md`.

## Cara pasang

1. Ekstrak paket ke folder baru; jangan menimpa 5.5.
2. Jalankan `0_pasang.bat`, lalu `0b_pasang_matting.bat`, lalu `doctor.bat`.
3. Salin folder `proyek/` lama bila perlu.
4. Pasang skill dari `01_CLAUDE_SKILL/hybrid-motion-studio.zip`.
