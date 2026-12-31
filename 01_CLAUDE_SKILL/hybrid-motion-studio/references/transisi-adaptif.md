# Transisi Adaptif

Transisi adalah pilihan naratif. Default `potong`.

Catatan penting: transisi menganimasikan **lapisan grafis** adegan yang masuk (teks, kartu, latar adegan). Ini bukan crossfade antar-rekaman; cutout subjek dan bingkai video digerakkan lewat `subjek` dan `bingkai_video`.

## Peta nuansa

| Nuansa | Pilihan | Hindari |
| --- | --- | --- |
| Reflektif, renungan | `pudar`, `dissolve_soft`, `liquid` (durasi 0.5–0.8) | `whip`, `glitch`, `zoom_blur` |
| Edukasi, penjelasan | `potong`, `wipe`, `slide_up` | efek cair beruntun |
| Energi, hook | `whip`, `zoom_blur`, `glitch` (hemat) | dipakai di tiap adegan |
| Cerita, pergantian waktu/tempat | `dissolve_soft`, `morph`, `iris` | `glitch` |

`humor_mode: "mati"`: `whip` ditolak, `zoom_blur` diperingatkan.

## Katalog (12)

| ID | Rasa | Durasi bawaan (dtk) |
| --- | --- | --- |
| `potong` | langsung | – |
| `pudar` `wipe` `slide` `iris` `glitch` | gaya lama | 0.28 |
| `whip` | cepat | 0.28 (`FX_WHIP_PAN.duration`) |
| `liquid` | tepi cair naik | 0.45 |
| `morph` | bentuk membulat membuka | 0.45 |
| `zoom_blur` | hentakan masuk | 0.32 |
| `slide_up` | naik dari bawah | 0.36 |
| `dissolve_soft` | larut lembut | 0.60 |

`transisi_durasi` (0.08–1.5 dtk) mengganti bawaan.

## SFX otomatis pengiring

`whip`/`wipe` → whoosh; `zoom_blur`, `morph` → `whoosh_deep`; `slide_up` → `riser_soft`; `dissolve_soft` → `chime_rise`; `pudar` → `shimmer`. Pada plan 5.6, menulis `sfx` di adegan (termasuk `[]`) menggantikan seluruh SFX otomatis adegan itu.
