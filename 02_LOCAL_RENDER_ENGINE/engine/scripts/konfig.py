"""Profil pengguna/proyek. Urutan: profil.json di folder kerja (atau env HMS_PROFIL) menimpa bawaan."""
import json, os, sys
from pathlib import Path

BAWAAN = {
    "nama_proyek": "Proyek Video", "akun": [], "bahasa": "id", "kata_per_menit": 140,
    "durasi_target": [60, 90],
    "subtitle": {"preset": "tegas", "font": "Inter ExtraBold", "ukuran": 70},
    "audio": {"lufs_vokal": -14.0, "true_peak": -1.5, "lufs_ambien": -30.0, "lufs_musik": -26.0, "sfx": True, "volume_sfx": 1.35, "sfx_gain": 0.45, "sfx_puncak": 0.5, "duck_sfx": 0.25,
              "vo_clean_file": "auto", "vo_clean_offset": 0.0, "duck_threshold": 0.02, "duck_gain": 0.42,
              "sidechain_threshold": 0.035, "sidechain_ratio": 7.0, "sidechain_attack_ms": 35.0, "sidechain_release_ms": 420.0, "sidechain_makeup": 1.0},
    "ekspor": {"lebar": 1080, "crf": 18, "preset": "medium"},
}


def _gabung(dasar, atas, jalur=""):
    if not isinstance(atas, dict):
        sys.exit(f"profil: '{jalur}' harus objek JSON")
    out = dict(dasar)
    for k, v in atas.items():
        if k.startswith("_"):
            continue
        if k not in dasar:
            sys.exit(f"profil: kunci tidak dikenal '{jalur}{k}'")
        d = dasar[k]
        if isinstance(d, dict):
            out[k] = _gabung(d, v, f"{jalur}{k}.")
        else:
            angka = isinstance(d, (int, float)) and not isinstance(d, bool)
            cocok = (isinstance(v, (int, float)) and not isinstance(v, bool)) if angka else isinstance(v, type(d))
            if not cocok:
                sys.exit(f"profil: tipe salah pada '{jalur}{k}'")
            out[k] = v
    return out


def muat(folder="."):
    f = Path(os.environ.get("HMS_PROFIL") or Path(folder) / "profil.json")
    if not f.exists():
        if os.environ.get("HMS_PROFIL"):
            sys.exit(f"profil tidak ditemukan: {f}")
        return _gabung(BAWAAN, {})
    try:
        isi = json.loads(f.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        sys.exit(f"profil bukan JSON yang valid ({f}): {e}")
    p = _gabung(BAWAAN, isi)
    a, e = p["audio"], p["ekspor"]
    for ok, pesan in ((-30 <= a["lufs_vokal"] <= -8, "audio.lufs_vokal -30..-8"), (-9 <= a["true_peak"] <= -0.5, "audio.true_peak -9..-0.5"),
                      (-50 <= a["lufs_ambien"] <= -20, "audio.lufs_ambien -50..-20"), (-45 <= a["lufs_musik"] <= -18, "audio.lufs_musik -45..-18"),
                      (0 <= a["volume_sfx"] <= 2, "audio.volume_sfx 0..2"),
                      (0.1 <= a["sfx_gain"] <= 1, "audio.sfx_gain 0.1..1"),
                      (0.2 <= a["sfx_puncak"] <= 0.95, "audio.sfx_puncak 0.2..0.95"),
                      (0 <= a["duck_sfx"] <= 0.8, "audio.duck_sfx 0..0.8"),
                      (a["vo_clean_file"] == "auto" or (isinstance(a["vo_clean_file"], str) and Path(a["vo_clean_file"]).name == a["vo_clean_file"]), "audio.vo_clean_file: auto atau nama file dalam folder proyek"),
                      (-10 <= a["vo_clean_offset"] <= 10, "audio.vo_clean_offset -10..10"),
                      (0 <= a["duck_threshold"] <= 0.5, "audio.duck_threshold 0..0.5"),
                      (0 <= a["duck_gain"] <= 1, "audio.duck_gain 0..1"),
                      (0.001 <= a["sidechain_threshold"] <= 0.5, "audio.sidechain_threshold 0.001..0.5"),
                      (1 <= a["sidechain_ratio"] <= 20, "audio.sidechain_ratio 1..20"),
                      (1 <= a["sidechain_attack_ms"] <= 300, "audio.sidechain_attack_ms 1..300"),
                      (20 <= a["sidechain_release_ms"] <= 1500, "audio.sidechain_release_ms 20..1500"),
                      (1 <= a["sidechain_makeup"] <= 4, "audio.sidechain_makeup 1..4"), (e["lebar"] in (720, 1080), "ekspor.lebar 720|1080"),
                      (14 <= e["crf"] <= 30, "ekspor.crf 14..30"), (e["preset"] in ("ultrafast", "veryfast", "fast", "medium", "slow"), "ekspor.preset"),
                      (90 <= p["kata_per_menit"] <= 200, "kata_per_menit 90..200"), (40 <= p["subtitle"]["ukuran"] <= 100, "subtitle.ukuran 40..100"),
                      (p["subtitle"]["preset"] in ("tegas", "bersih", "kotak"), "subtitle.preset tegas|bersih|kotak"),
                      (p["subtitle"]["font"].replace(" ", "").replace("-", "").isalnum(), "subtitle.font: nama font saja")):
        if not ok:
            sys.exit(f"profil: nilai di luar batas: {pesan}")
    return p
