#!/usr/bin/env python3
"""Orkestrator Hybrid Motion Studio 5.6 (Mendukung Link Google Drive & Folder Proyek)."""
from __future__ import annotations
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROYEK_DIR = ROOT / "proyek"
CLI = ROOT / "engine" / "scripts" / "hms_cli.py"


def set_github_output(key: str, value: str):
    out_file = os.environ.get("GITHUB_OUTPUT")
    if out_file:
        with open(out_file, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


def run_step(*args):
    cmd = [sys.executable, str(CLI), *[str(a) for a in args]]
    print("\n========================================", flush=True)
    print("MENJALANKAN:", " ".join(cmd), flush=True)
    print("========================================", flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def sanitize_slug(raw: str) -> str:
    clean = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    parts = [p for p in clean.split("-") if p][:6]
    return "-".join(parts) or "proyek-1"


def download_from_gdrive(url: str, dest_dir: Path):
    dest_dir.mkdir(parents=True, exist_ok=True)
    dl_tmp = ROOT / "_gdrive_tmp"
    if dl_tmp.exists():
        shutil.rmtree(dl_tmp)
    dl_tmp.mkdir(parents=True, exist_ok=True)

    print(f"Mengunduh bahan proyek dari Google Drive: {url}", flush=True)
    if "/folders/" in url:
        subprocess.run(
            [sys.executable, "-m", "gdown", "--folder", url, "-O", str(dl_tmp)],
            check=True,
        )
    else:
        subprocess.run(
            [sys.executable, "-m", "gdown", "--fuzzy", url, "-O", str(dl_tmp) + "/"],
            check=True,
        )

    # Ekstrak jika file yang diunduh berbentuk .zip
    for item in list(dl_tmp.rglob("*.zip")):
        print(f"Mengekstrak arsip: {item.name}", flush=True)
        with zipfile.ZipFile(item, "r") as zf:
            zf.extractall(dl_tmp / "_extracted")
        item.unlink()

    # Pindahkan semua file media/proyek langsung ke dest_dir (ratakan subfolder tunggal)
    ignore_names = {".ds_store", "thumbs.db", "desktop.ini"}
    for f in dl_tmp.rglob("*"):
        if not f.is_file() or f.name.lower() in ignore_names or "__macosx" in f.parts:
            continue
        target = dest_dir / f.name
        shutil.move(str(f), str(target))
        print(f"Siap: {target.name} ({target.stat().st_size / (1024*1024):.2f} MB)", flush=True)

    shutil.rmtree(dl_tmp, ignore_errors=True)


def detect_slug() -> str:
    manual = (os.environ.get("INPUT_SLUG") or "").strip()
    if manual:
        return sanitize_slug(manual)

    try:
        r = subprocess.run(
            ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        for line in r.stdout.splitlines():
            m = re.match(r"^02_LOCAL_RENDER_ENGINE/proyek/([^/]+)/", line.strip())
            if m:
                candidate = sanitize_slug(m.group(1))
                if (PROYEK_DIR / candidate).is_dir():
                    return candidate
    except Exception:
        pass

    subdirs = [d for d in PROYEK_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")]
    if subdirs:
        latest = max(subdirs, key=lambda d: max((p.stat().st_mtime for p in d.rglob("*")), default=d.stat().st_mtime))
        return sanitize_slug(latest.name)

    return "proyek-1"


def collect_deliverables(slug: str, proj_path: Path, mode: str) -> Path:
    export_dir = ROOT / "_github_artifacts" / f"{mode}_{slug}"
    if export_dir.exists():
        shutil.rmtree(export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    out_sub = proj_path / "output"
    if out_sub.is_dir():
        for item in out_sub.rglob("*"):
            if item.is_file():
                dest = export_dir / item.relative_to(out_sub)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dest)

    # Ambil semua file video/thumbnail hasil render meskipun slug input berbeda dari plan["slug"]
    for pattern in ("hasil_*.mp4", "pratinjau_*.mp4", "*_kandidat_thumb.jpg"):
        for src in proj_path.glob(pattern):
            if src.is_file():
                shutil.copy2(src, export_dir / src.name)

    keep_names = [
        f"hasil_{slug}.mp4",
        f"pratinjau_{slug}.mp4",
        f"{slug}_kandidat_thumb.jpg",
        "thumbnail.jpg",
        "thumbnail.png",
        "QC_REPORT.txt",
        "HMS_RENDER_HANDOFF.json",
        "HMS_TO_CLAUDE.json",
        "HMS_TO_CLAUDE.md",
        "MEDIA_REPORT.json",
        "AUDIO_SYNC_REPORT.json",
        "LAPORAN_KOMPOSISI.json",
        "VOICE_MARKERS_REPORT.md",
        "sub_final.srt",
        "vo_source.wav",
    ]
    for name in keep_names:
        src = proj_path / name
        if src.is_file():
            shutil.copy2(src, export_dir / name)

    return export_dir


def main():
    slug = detect_slug()
    proj_path = PROYEK_DIR / slug
    proj_path.mkdir(parents=True, exist_ok=True)

    gdrive_url = (os.environ.get("GDRIVE_URL") or "").strip()
    if gdrive_url:
        download_from_gdrive(gdrive_url, proj_path)

    files_in_proj = [p for p in proj_path.iterdir() if p.is_file() and p.name != "BACA.txt"]
    if not files_in_proj:
        raise SystemExit(
            f"Folder proyek {proj_path} kosong. Masukkan link Google Drive saat menjalankan workflow, "
            "atau unggah file proyek ke folder tersebut."
        )

    print(f"Memproses proyek: {slug}", flush=True)
    run_step("doctor")

    video_exts = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
    raw_videos = [
        p for p in proj_path.iterdir()
        if p.is_file() and p.suffix.lower() in video_exts and not p.name.endswith("_siap.mp4")
    ]
    ready_video = proj_path / f"{slug}_siap.mp4"
    if raw_videos and not ready_video.is_file():
        run_step("siapkan", slug)

    scene_plan = proj_path / "scene_plan.json"
    if scene_plan.is_file():
        try:
            import json
            plan_data = json.loads(scene_plan.read_text(encoding="utf-8"))
            plan_slug = sanitize_slug(str(plan_data.get("slug") or ""))
            if plan_slug and plan_slug != slug:
                target_proj = PROYEK_DIR / plan_slug
                target_proj.mkdir(parents=True, exist_ok=True)
                for item in proj_path.iterdir():
                    if item.is_file() and item.name != "BACA.txt":
                        shutil.move(str(item), str(target_proj / item.name))
                slug = plan_slug
                proj_path = target_proj
                scene_plan = proj_path / "scene_plan.json"
                print(f"Menyelaraskan nama proyek sesuai scene_plan.json: {slug}", flush=True)
        except Exception as exc:
            print(f"Catatan pembacaan slug scene_plan.json: {exc}", flush=True)

    if not scene_plan.is_file():
        print("scene_plan.json belum ada -> membuat paket Handoff untuk Claude...", flush=True)
        run_step("handoff", slug)
        export_dir = collect_deliverables(slug, proj_path, "handoff")
        set_github_output("artifact_dir", export_dir.relative_to(ROOT).as_posix())
        set_github_output("artifact_name", f"handoff-{slug}")
        print(f"SELESAI (Handoff): Unduh 'handoff-{slug}' di bagian Artifacts.", flush=True)
        return

    run_step("cek", slug)
    run_step("render", slug)

    export_dir = collect_deliverables(slug, proj_path, "hasil")
    set_github_output("artifact_dir", export_dir.relative_to(ROOT).as_posix())
    set_github_output("artifact_name", f"hasil-render-{slug}")
    print(f"SELESAI (Render Final): Unduh 'hasil-render-{slug}' di bagian Artifacts.", flush=True)


if __name__ == "__main__":
    main()
