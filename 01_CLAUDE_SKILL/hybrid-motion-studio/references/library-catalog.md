# Katalog Ringkas FX, MG, Transisi, Ikon, dan Partikel

Ini adalah katalog panggilan. Jangan salin definisi/asset ke prompt tiap proyek—gunakan ID dan parameter saja.

## FX (15)

`FX_PUNCH_IN`, `FX_DRIFT_25D`, `FX_WHIP_PAN`, `FX_FLASH_CUT`, `FX_FILM_GRADE`, `FX_BG_DEPTH`, `FX_ZOOM_BREATHE`, `FX_PARALLAX_TILT`, `FX_SHAKE_SOFT`, `FX_RGB_SPLIT`, `FX_VIGNETTE_PULSE`, `FX_SUBJECT_SLIDE`, `FX_SUBJECT_ZOOM_POP`, `FX_SUBJECT_GLOW_RIM`, `FX_FRAME_FLOAT`.

## MG (28)

`MG_HOOK_BANNER`, `MG_VOX_CUTOUT`, `MG_KINETIC_SUB`, `MG_STAT_COUNTER`, `MG_CALLOUT_PIN`, `MG_LOWER_THIRD`, `MG_DUST_PARTICLES`, `MG_PAPER_GRAIN`, `MG_GLASS_CARD`, `MG_PHONE_MOCKUP`, `MG_PROGRESS`, `MG_HIGHLIGHT`, `MG_ICON_PROP`, `MG_TICKER`, `MG_QUOTE_CARD`, `MG_BEFORE_AFTER`, `MG_CHECKLIST`, `MG_ARROW_FLOW`, `MG_COUNTDOWN`, `MG_CTA_BUTTON`, `MG_TIMELINE_STRIP`, `MG_KEYWORD_PILL`, `MG_FRAME_CHROME`, `MG_KINETIC_TITLE`, `MG_WORD_STAGGER`, `MG_MASK_REVEAL`, `MG_SUBJECT_CALLOUT`, `MG_CAPTION_STRIP`.

## Transisi (12)

`potong`, `pudar`, `whip`, `wipe`, `slide`, `iris`, `glitch`, `liquid`, `morph`, `zoom_blur`, `slide_up`, `dissolve_soft`. Pilih sesuai energi, bukan sekadar variasi; `whip`/`glitch` dipakai hemat dan tidak untuk materi reflektif atau `humor_mode=mati`.

## SFX (14)

`whoosh_soft`, `whoosh_fast`, `whoosh_deep`, `riser_soft`, `chime_rise`, `wisdom_chime`, `shimmer`, `pop_card`, `type_click`, `impact_low`, `counter_tick`, `paper_tear`, `rising_sparks`, `ambient_room_tone`.

`"sfx": [{"name": "chime_rise", "at": 0.3, "volume": 0.5}]` — `at` detik lokal, `volume` 0–1.5.

## Latar gerak (4)

`parallax-grid`, `mesh-glow`, `aurora-flow`, `liquid-mesh`.

## Partikel (10)

`ambient-dust`, `digital-pulse`, `bokeh-night`, `rain-mist`, `rising-sparks`, `sakura-petals`, `starfield`, `ember-glow`, `tech-grid`, `snow-soft`.

## Ikon dan reusable SVG

Gunakan `smartphone`, `heart-handshake`, `book-open`, `chart-line`, `shield-check`, `lightbulb`, `leaf`, `target`, `volume-2`, `camera`, dan nama file lain yang tersedia di `assets/icons/` atau `assets/svg-kit/`. Bundel bawaan HMS adalah SVG orisinal lokal; gunakan script sync untuk mengambil ikon upstream Tabler resmi saat online. Jangan melabeli ikon custom sebagai upstream.

## Contoh scene ringkas

```json
{"id":2,"mulai":4.5,"selesai":8.0,"komposisi":"floating_card","mode_visual":"A","judul":"Satu langkah lebih baik","sisi":"kanan","ikon":["heart-handshake"],"fx":[{"id":"FX_DRIFT_25D","params":{"amount":9}}],"mg":[{"id":"MG_GLASS_CARD","params":{"title":"Inti Pesan","text":"Tindakan sederhana hari ini"}}],"particles":"ambient-dust","particle_density":0.28}
```

Sesuaikan timing/teks dengan narasi sebenarnya. Maksimal 2–3 fokus visual dalam satu scene.
