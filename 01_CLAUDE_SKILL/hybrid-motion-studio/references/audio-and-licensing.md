# SFX, BGM, Audio Sync, dan Lisensi

## Procedural SFX

`python engine/scripts/sfx_synth.py` membuat file WAV orisinal di `engine/assets/sfx/` dengan Python standard library, tanpa sampel pihak ketiga. Paket meliputi:

- `whoosh_soft`, `whoosh_fast`
- `pop_card`, `type_click`, `counter_tick`
- `impact_low`, `wisdom_chime`, `shimmer`
- `ambient_room_tone`, `rising_sparks`, `paper_tear`

SFX prosedural engine dilepas dengan CC0 1.0 sebagaimana catatan `assets/sfx/LICENSE.md`. Lisensi ini tidak berlaku untuk file yang ditambahkan pengguna.

## Penempatan SFX

`sfx_mapper.py` menempatkan efek berdasarkan scene start, transisi, komposisi, atau field `sfx` eksplisit. Contoh ringkas:

```json
"sfx": [{"name":"pop_card","at":0.18,"volume":0.55}]
```

`at` dihitung relatif terhadap awal scene. Gunakan efek dengan volume rendah dan jangan menabrak konsonan/narasi. Auto mapping adalah default; tambahkan manual hanya untuk momen yang benar-benar penting.

## BGM catalog

Folder mood: `calm-reflective`, `warm-story`, `tense-hook`, `uplifting`. Tidak ada rekaman musik pihak ketiga yang disertakan tanpa audit izin per karya.

Pencarian menggunakan Openverse Audio:

```bash
set OPENVERSE_TOKEN=...   # CMD sementara
python engine/scripts/bgm_catalog.py search "warm piano reflective" --mood warm-story
python engine/scripts/bgm_catalog.py download <ID> --confirm-license --mood warm-story
python engine/scripts/select_bgm.py list
python engine/scripts/select_bgm.py copy <nama-file> proyek/<slug>
```

Token OAuth Openverse hanya untuk pencarian API; unduhan memerlukan internet. Allowlist menerima CC0, Public Domain Mark, CC BY, dan CC BY-SA. CC BY/SA mewajibkan atribusi; ShareAlike dapat membawa kewajiban distribusi turunan dengan lisensi serupa. Verifikasi halaman sumber, atribusi, versi lisensi, dan hak komersial sebelum render/publikasi. Metadata platform dapat keliru; file sidecar `.LICENSE.txt` dan `catalog.json` menyimpan sumber, pencipta, lisensi, serta SHA-256. Tanpa token atau verifikasi, gunakan audio milik sendiri atau BGM yang haknya sudah jelas.

## Auto-ducking

`audio_engine.py` memprioritaskan `vo_clean.wav`. BGM dinormalisasi, lalu FFmpeg `sidechaincompress` menggunakan VO sebagai sidechain; bila filter gagal, engine memakai envelope ducking fallback. Atur pada `profil.json`:

- `sidechain_threshold`: ambang deteksi
- `sidechain_ratio`: kekuatan kompresi
- `sidechain_attack_ms`: kecepatan turunnya BGM
- `sidechain_release_ms`: kecepatan BGM kembali
- `sidechain_makeup`: kompensasi gain

Audio final diselaraskan dengan jumlah frame output (30 fps × 1600 sampel stereo 48 kHz per frame). SFX ditambahkan setelah pemangkasan menggunakan timestamp timeline output.
