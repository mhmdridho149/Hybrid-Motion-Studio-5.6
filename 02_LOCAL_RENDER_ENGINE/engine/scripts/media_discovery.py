#!/usr/bin/env python3
"""Auto-Discovery media proyek HMS v5.4.

Penamaan file bebas: mesin mendeteksi video, audio enhanced, transkrip (`.srt`),
dan sidecar word-level (`.words.json`) dari isi folder proyek berdasarkan tipe
stream (FFprobe), base name, dan kecocokan durasi. Jika ada lebih dari satu
kandidat yang sah, mesin TIDAK memilih acak: ia membaca `hms_project.json` atau
berhenti dan menampilkan pilihan ke pengguna.

Pakai langsung:
    python media_discovery.py <folder_proyek> [--json laporan.json]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi", ".mpg", ".mpeg", ".ts"}
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".wma"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
# File kerja internal mesin tidak pernah menjadi kandidat sumber.
RESERVED_STEMS = {"hms_project", "scene_plan", "profil", "profile", "thumbnail", "media_report",
                  "audio_sync_report", "audio_prep_report", "durasi", "voice_markers_report",
                  "vo_source", "vo_clean",
                  # Subtitle turunan mesin (hasil proses/render). Tidak boleh dianggap
                  # sebagai transkrip input supaya re-render proyek lama tidak memicu
                  # konflik `.srt` duplikat yang memaksa pengguna menghapus manual.
                  "sub_final", "sub_voice_clean_source"}
# Prefiks nama subtitle turunan mesin. Transkrip input dari pengguna tidak memakai
# prefiks ini (input lazim: `transkrip.srt`, `sub.srt`, `vo.srt`).
DERIVED_SRT_PREFIXES = ("sub_",)
# Petunjuk nama untuk memprioritaskan kandidat audio bersih.
AUDIO_HINTS = ("enhanced", "enhance", "clean", "master", "final", "mixed", "mixdown",
               "vo_", "_vo", "voice", "vokal", "suara", "bersih", "dubbing")
NON_VOICE_HINTS = ("bgm", "music", "musik", "instrument", "karaoke", "tone", "ambient")


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=600)
    except FileNotFoundError:
        sys.exit(f"{cmd[0]} tidak ditemukan. Pasang FFmpeg dan tambahkan ke PATH.")


def _probe(path: Path) -> dict:
    r = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if r.returncode:
        return {"_error": (r.stderr or "ffprobe gagal").strip()}
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return {"_error": "ffprobe mengembalikan JSON tidak valid"}


def _kinds(info: dict) -> set[str]:
    return {s.get("codec_type") for s in info.get("streams", []) if s.get("codec_type")}


def _duration(info: dict):
    try:
        return float(info.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        return None


def _is_reserved(path: Path) -> bool:
    name = path.name.lower()
    stem = path.stem.lower()
    return (stem in RESERVED_STEMS or name.endswith(".words.json")
            or (path.suffix.lower() == ".srt" and stem.startswith(DERIVED_SRT_PREFIXES))
            or name.startswith("hasil_") or name.startswith("pratinjau_")
            or ".tmp." in name or name.endswith(".tmp") or stem.endswith(".tmp"))


def _score_audio(name: str) -> tuple[int, int]:
    low = name.lower()
    if any(h in low for h in NON_VOICE_HINTS):
        return (-2, 0)
    return (sum(1 for h in AUDIO_HINTS if h in low), 1)


def _words_path_for(srt: Path) -> Path | None:
    """`.words.json` di samping SRT: `x.srt` → `x.words.json`, `x.srt.words.json`, atau `x.words.srt`."""
    for cand in (srt.with_suffix(".words.json"), Path(str(srt) + ".words.json"),
                 srt.with_name(srt.stem + ".words.json"), srt.with_suffix("").with_suffix(".words.json")):
        if cand.is_file():
            return cand
    return None


def _read_override(folder: Path) -> dict:
    f = folder / "hms_project.json"
    if not f.is_file():
        return {}
    try:
        data = json.loads(f.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError as e:
        sys.exit(f"hms_project.json bukan JSON valid: {e}")


def _pick_one(candidates: list[Path], override: str | None, label: str):
    """Kembalikan (nama, ambiguous, warnings)."""
    warnings = []
    if override:
        p = Path(override)
        if not (p.is_absolute()):
            p = candidates[0].parent / p if candidates else p
        match = next((c for c in candidates if c.name == Path(override).name), None)
        if match:
            return match.name, False, warnings
        # Override menunjuk file yang tidak terdeteksi: tetap hormati bila ada di folder.
        f = (candidates[0].parent / Path(override).name) if candidates else Path(override)
        if f.is_file():
            warnings.append(f"hms_project.json: '{label}' = '{override}' dipakai walau tidak terklasifikasi otomatis; periksa tipe file.")
            return f.name, False, warnings
        warnings.append(f"hms_project.json: '{label}' = '{override}' tidak ditemukan; kembali ke deteksi otomatis.")
    if not candidates:
        return None, False, warnings
    if len(candidates) == 1:
        return candidates[0].name, False, warnings
    return None, True, warnings


def discover(folder, override: dict | None = None) -> dict:
    folder = Path(folder)
    if not folder.is_dir():
        sys.exit(f"Folder proyek tidak ditemukan: {folder}")
    override = override if override is not None else _read_override(folder)
    warnings: list[str] = []

    files = [p for p in sorted(folder.iterdir()) if p.is_file() and not _is_reserved(p)]
    videos: list[Path] = []
    audios: list[Path] = []
    srt_files: list[Path] = []
    images: list[Path] = []
    info_cache: dict[Path, dict] = {}

    for p in files:
        ext = p.suffix.lower()
        if ext in IMAGE_EXT:
            images.append(p)
            continue
        if p.name.lower().endswith(".words.json"):
            continue
        if ext == ".srt":
            srt_files.append(p)
            continue
        if ext in VIDEO_EXT or ext in AUDIO_EXT:
            info = info_cache.setdefault(p, _probe(p))
            if "_error" in info:
                warnings.append(f"{p.name}: {info['_error']}")
                continue
            kinds = _kinds(info)
            if "video" in kinds:
                videos.append(p)
            elif "audio" in kinds and ext in AUDIO_EXT:
                audios.append(p)

    # --- VIDEO (utamakan rekaman asli; `<slug>_siap.mp4` hanya dipakai bila tak ada lain) ---
    core_videos = [p for p in videos if not p.stem.lower().endswith("_siap")]
    video_pool = core_videos or videos
    video_name, video_amb, w = _pick_one(video_pool, override.get("video"), "video")
    warnings += w
    if video_amb:
        daftar = ", ".join(f"`{p.name}`" for p in video_pool)
        raise SystemExit(
            "Auto-discovery menemukan lebih dari satu kandidat VIDEO: " + daftar +
            ".\nSistem tidak memilih acak. Tentukan satu file di `hms_project.json` "
            '(contoh: {"video": "IMG_4821.mp4"}) atau sisakan satu video di folder.')
    if not video_name:
        raise SystemExit("Auto-discovery tidak menemukan file video di " + str(folder) +
                         ". Taruh rekaman (.mp4/.mov/.mkv/...) di folder proyek.")
    video = folder / video_name
    video_info = info_cache.setdefault(video, _probe(video))
    video_dur = _duration(video_info)

    # --- ENHANCED AUDIO (eksternal; tanpa denoise internal) ---
    audios_sorted = sorted(audios, key=lambda p: _score_audio(p.name), reverse=True)
    audio_name, audio_amb, w = _pick_one(audios_sorted, override.get("enhanced_audio"), "enhanced_audio")
    warnings += w
    if audio_amb:
        daftar = ", ".join(f"`{p.name}`" for p in audios_sorted)
        raise SystemExit(
            "Auto-discovery menemukan lebih dari satu kandidat AUDIO: " + daftar +
            ".\nSistem tidak memilih acak. Tentukan satu file di `hms_project.json` "
            '(contoh: {"enhanced_audio": "hasil-enhanced.wav"}) atau sisakan satu audio bersih.')
    enhanced = folder / audio_name if audio_name else None
    if audio_name and _score_audio(audio_name)[0] <= 0:
        warnings.append(f"audio '{audio_name}' tidak memuat penanda 'enhanced/clean/vo'; pastikan ini file bersih, bukan BGM/musik.")
    has_embedded_audio = "audio" in _kinds(video_info)
    if enhanced is None:
        if has_embedded_audio:
            warnings.append("Tidak ada audio enhanced terpisah; engine memakai audio tertanam dari video. Untuk kualitas terbaik, sediakan audio hasil alat pembersih eksternal.")
        else:
            warnings.append("Tidak ada audio enhanced dan video tidak memiliki track audio; render akan senyap. Sediakan audio bersih.")

    # --- TRANSCRIPT + WORDS ---
    trans_name, trans_amb, w = _pick_one(srt_files, override.get("transcript"), "transcript")
    warnings += w
    if trans_amb:
        daftar = ", ".join(f"`{p.name}`" for p in srt_files)
        raise SystemExit(
            "Auto-discovery menemukan lebih dari satu TRANSKRIP .srt: " + daftar +
            ".\nTentukan satu di `hms_project.json` (contoh: {\"transcript\": \"transkrip-final.srt\"}).")
    transcript = folder / trans_name if trans_name else None
    words = None
    if transcript is not None:
        wp = _words_path_for(transcript)
        if override.get("words"):
            cand = folder / override["words"]
            words = cand if cand.is_file() else (_words_path_for(transcript))
            if cand.is_file() and wp and cand != wp:
                warnings.append(f"hms_project.json menunjuk words '{cand.name}' berbeda dari sidecar otomatis '{wp.name}'.")
        else:
            words = wp

    # --- Validasi sinkronisasi (durasi) ---
    sync = {"video_duration_s": round(video_dur, 4) if video_dur else None,
            "enhanced_audio_duration_s": None, "duration_drift_s": None, "within_tolerance": None}
    if enhanced is not None:
        a_dur = _duration(_probe(enhanced))
        sync["enhanced_audio_duration_s"] = round(a_dur, 4) if a_dur else None
        if a_dur and video_dur:
            drift = abs(a_dur - video_dur)
            sync["duration_drift_s"] = round(drift, 4)
            sync["within_tolerance"] = drift <= (1.5 / 30)
            if not sync["within_tolerance"]:
                warnings.append(f"Durasi audio enhanced bergeser {drift:.3f}s dari video; melebihi 1,5 frame. Timeline harus identik (tanpa trim/speed diam-diam).")

    override_used = bool(override)
    return {
        "folder": str(folder),
        "video": video_name,
        "enhanced_audio": audio_name,
        "transcript": trans_name,
        "words": words.name if words else None,
        "duration_s": round(video_dur, 4) if video_dur else None,
        "has_embedded_audio": has_embedded_audio,
        "candidates": {"video": [p.name for p in video_pool], "audio": [p.name for p in audios_sorted],
                       "transcript": [p.name for p in srt_files], "image": [p.name for p in images]},
        "override_used": override_used,
        "ambiguous": False,
        "sync": sync,
        "contact_sheet": next((p.name for p in images if "contact" in p.name.lower()), None),
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    hasil = discover(args.folder)
    teks = json.dumps(hasil, ensure_ascii=False, indent=2)
    if args.json:
        args.json.write_text(teks, encoding="utf-8")
    print(teks)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"Auto-discovery gagal: {exc}")
