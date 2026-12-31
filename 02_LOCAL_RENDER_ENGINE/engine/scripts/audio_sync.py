#!/usr/bin/env python3
"""Verifikasi sinkronisasi audio enhanced (v5.4).

Sejak v5.4 engine TIDAK lagi melakukan denoise atau membuat audio perantara
internal. Pengguna menghadirkan audio bersih (enhanced) dari alat pembersih
mandiri. Modul ini hanya memverifikasi bahwa audio tersebut berada pada
timeline yang sama dengan video (durasi identik) dan menulis laporannya.

Pakai: python audio_sync.py <video> <audio_enhanced> [--project-dir DIR]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def _run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace")


def durasi(path: Path) -> float:
    p = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or f"Tidak bisa membaca durasi {path.name}")
    return float(p.stdout.strip())


def verifikasi(video: Path, audio: Path | None, folder: Path, toleransi_frames: float = 1.5) -> dict:
    """Pastikan audio enhanced sejalan dengan timeline video asli."""
    video, folder = Path(video), Path(folder)
    dur_video = durasi(video)
    toleransi = toleransi_frames / 30.0
    if audio is None:
        report = {
            "status": "audio_enhanced_tidak_ada",
            "source_video": video.name,
            "audio_enhanced": None,
            "video_duration_s": round(dur_video, 4),
            "note": ("Tidak ada audio enhanced terpisah. Engine memakai audio tertanam dari video; "
                     "untuk kualitas terbaik sediakan hasil alat pembersih eksternal (nama bebas, "
                     "disarankan memuat penanda 'enhanced' atau 'clean')."),
        }
    else:
        audio = Path(audio)
        dur_audio = durasi(audio)
        drift = abs(dur_audio - dur_video)
        ok = drift <= toleransi
        report = {
            "status": "sinkron" if ok else "tidak_sinkron",
            "source_video": video.name,
            "audio_enhanced": audio.name,
            "video_duration_s": round(dur_video, 4),
            "audio_duration_s": round(dur_audio, 4),
            "duration_drift_s": round(drift, 5),
            "tolerance_s": round(toleransi, 5),
            "note": ("Audio enhanced dan video berada pada timeline yang sama." if ok else
                     "Durasi audio enhanced dan video berbeda. Timeline harus identik: tanpa pemotongan "
                     "silence atau perubahan speed diam-diam dari alat audio. Perbaiki sumber sebelum render."),
        }
    (folder / "AUDIO_SYNC_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video", type=Path)
    ap.add_argument("audio", type=Path, nargs="?")
    ap.add_argument("--project-dir", type=Path, default=None)
    args = ap.parse_args()
    folder = args.project_dir or args.video.parent
    report = verifikasi(args.video, args.audio, folder)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] in ("sinkron", "audio_enhanced_tidak_ada") else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"Verifikasi audio gagal: {exc}")
