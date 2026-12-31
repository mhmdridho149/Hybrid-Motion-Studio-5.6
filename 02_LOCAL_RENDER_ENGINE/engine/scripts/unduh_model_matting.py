#!/usr/bin/env python3
"""Unduh model matting (default: MODNet ONNX) ke engine/assets/models/.

URL dikonfigurasi dengan prioritas:
  1. Argumen `--url <URL>`.
  2. Variabel lingkungan `HMS_MODNET_URL`.
  3. File `engine/assets/models/matting_url.txt` (satu baris URL per file; baris diawali `#` diabaikan).

Contoh:
  python engine\\scripts\\unduh_model_matting.py --url https://example.com/modnet.onnx
"""
from __future__ import annotations
import argparse
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "engine" / "assets" / "models"
TARGET = MODELS / "modnet.onnx"
CONFIG = MODELS / "matting_url.txt"


def resolve_url(cli_url: str | None) -> str | None:
    if cli_url and cli_url.strip():
        return cli_url.strip()
    env = os.environ.get("HMS_MODNET_URL")
    if env and env.strip():
        return env.strip()
    if CONFIG.is_file():
        for line in CONFIG.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                return line
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Unduh model matting ke engine/assets/models/.")
    ap.add_argument("--url", help="URL model .onnx (menimpa env/berkas konfigurasi).")
    ap.add_argument("--dest", default=str(TARGET), help="Tujuan file (default: engine/assets/models/modnet.onnx).")
    ap.add_argument("--force", action="store_true", help="Unduh ulang walau file sudah ada.")
    args = ap.parse_args()

    dest = Path(args.dest)
    if dest.is_file() and dest.stat().st_size > 0 and not args.force:
        print(f"Model sudah ada: {dest} (pakai --force untuk unduh ulang).")
        return 0

    url = resolve_url(args.url)
    if not url:
        print("URL model belum dikonfigurasi. Pilih salah satu:")
        print("  - set env  : set HMS_MODNET_URL=https://... (PowerShell: $env:HMS_MODNET_URL=\"https://...\")")
        print(f"  - berkas   : buat {CONFIG} berisi satu baris URL")
        print("  - argumen  : python engine\\scripts\\unduh_model_matting.py --url https://...")
        return 2

    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Mengunduh: {url}")
    print(f"Tujuan   : {dest}")
    try:
        urllib.request.urlretrieve(url, dest)
    except Exception as exc:  # noqa: BLE001 - pesan ringkas untuk pengguna
        print(f"Unduhan gagal: {exc}")
        if dest.exists() and dest.stat().st_size == 0:
            dest.unlink(missing_ok=True)
        return 1
    if not dest.is_file() or dest.stat().st_size == 0:
        print("Unduhan menghasilkan file kosong; dibatalkan.")
        dest.unlink(missing_ok=True)
        return 1
    print(f"Selesai: {dest} ({dest.stat().st_size / 1e6:.1f} MB).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
