# hybrid-motion-studio

Claude Skill untuk produksi video vertikal 9:16 melalui Hybrid Motion Studio 5.6.

- Instruksi utama: `SKILL.md`
- Referensi workflow/kreatif: `references/`
- Contoh kontrak dan helper validasi: `contoh/` dan `scripts/`

## Peran

Claude merancang; laptop adalah **Final Render Executor** yang mengeksekusi `scene_plan.json` apa adanya. Fallback engine hanya mengisi field kosong atau menghindari tabrakan, dan dilaporkan.

## Baru di 5.6

Grid komposisi dan anti-tabrakan, subjek dinamis, kinetic typography, lima transisi tambahan, bingkai video, keseimbangan SFX, thumbnail berlapis.

Runtime render tidak disimpan di direktori Skill. Pasang mesin dari `02_LOCAL_RENDER_ENGINE/` pada paket utama. Kontrak `scene_plan.json` 5.6 aditif dan tetap menerima rencana 5.4; rencana yang memakai field 5.6 butuh engine 5.6.
