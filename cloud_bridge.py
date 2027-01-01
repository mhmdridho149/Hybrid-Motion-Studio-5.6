#!/usr/bin/env python3
"""Jembatan Render GitHub Actions <-> GitHub Draft Releases (Auto-Cleanup Input)."""
from __future__ import annotations
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import requests

GITHUB_TOKEN = os.environ["GITHUB_TOKEN"].strip()
REPO = os.environ["GITHUB_REPOSITORY"].strip()
RELEASE_ID = os.environ["RELEASE_ID"].strip()

API_BASE = f"https://api.github.com/repos/{REPO}"
UPLOAD_BASE = f"https://uploads.github.com/repos/{REPO}"
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}

REPO_ROOT = Path(__file__).resolve().parent
ENGINE_DIR = (REPO_ROOT / "02_LOCAL_RENDER_ENGINE") if (REPO_ROOT / "02_LOCAL_RENDER_ENGINE" / "engine").is_dir() else REPO_ROOT
PROYEK_DIR = ENGINE_DIR / "proyek"
CLI_SCRIPT = ENGINE_DIR / "engine" / "scripts" / "hms_cli.py"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sanitize_slug(raw: str) -> str:
    clean = re.sub(r"[^a-z0-9-]+", "-", raw.strip().lower()).strip("-")
    parts = [p for p in clean.split("-") if p][:6]
    return "-".join(parts) or f"job-{RELEASE_ID}"


def get_release() -> dict:
    res = requests.get(f"{API_BASE}/releases/{RELEASE_ID}", headers=HEADERS, timeout=30)
    res.raise_for_status()
    return res.json()


def update_status(status: str, stage: str, message: str):
    rel = get_release()
    try:
        meta = json.loads(rel.get("body") or "{}")
    except Exception:
        meta = {}

    meta["status"] = status
    meta["stage"] = stage
    meta["message"] = message
    meta["updatedAt"] = now_iso()

    res = requests.patch(
        f"{API_BASE}/releases/{RELEASE_ID}",
        headers=HEADERS,
        json={"body": json.dumps(meta, ensure_ascii=False, indent=2)},
        timeout=30,
    )
    res.raise_for_status()
    print(f"[{status.upper()} | {stage}] {message}", flush=True)


def download_inputs(work_dir: Path) -> list[str]:
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    rel = get_release()
    assets = rel.get("assets", [])
    downloaded: list[str] = []

    dl_headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/octet-stream",
    }

    for asset in assets:
        name = asset["name"]
        if not name.startswith("input__"):
            continue
        clean_name = name[len("input__"):]
        dest = work_dir / clean_name
        dest.parent.mkdir(parents=True, exist_ok=True)

        with requests.get(asset["url"], headers=dl_headers, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)

        if dest.suffix.lower() == ".zip":
            print(f"Mengekstrak arsip bahan: {dest.name}", flush=True)
            with zipfile.ZipFile(dest, "r") as zf:
                for member in zf.infolist():
                    if member.is_dir():
                        continue
                    base_name = Path(member.filename).name
                    if not base_name or base_name.startswith(".") or "__MACOSX" in member.filename:
                        continue
                    (work_dir / base_name).write_bytes(zf.read(member.filename))
                    downloaded.append(base_name)
            dest.unlink()
        else:
            downloaded.append(clean_name)
            print(f"Unduh bahan: {clean_name} ({dest.stat().st_size / (1024*1024):.2f} MB)", flush=True)

    if not downloaded:
        raise RuntimeError("Tidak ada file bahan (input__) yang ditemukan pada Draft Release ini.")
    return downloaded


def delete_input_assets():
    """Hapus seluruh asset input__* di Draft Release agar ruang penyimpanan tetap bersih."""
    rel = get_release()
    deleted = 0
    for asset in rel.get("assets", []):
        if asset["name"].startswith("input__"):
            r = requests.delete(f"{API_BASE}/releases/assets/{asset['id']}", headers=HEADERS, timeout=30)
            if r.status_code in (200, 204):
                deleted += 1
                print(f"Auto-hapus bahan mentah: {asset['name']}", flush=True)
    return deleted


def run_cli(*args: str):
    cmd = [sys.executable, str(CLI_SCRIPT), *args]
    print("Menjalankan:", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(ENGINE_DIR), check=True)


def collect_clean_outputs(slug: str, work_dir: Path, mode: str) -> list[Path]:
    """Kumpulkan HANYA file hasil bersih sesuai tahap (tanpa file ganda)."""
    files: list[Path] = []
    if mode == "handoff":
        candidates = [
            "HMS_TO_CLAUDE.json",
            f"{slug}_kandidat_thumb.jpg",
            "AUDIO_SYNC_REPORT.json",
            "MEDIA_REPORT.json",
        ]
        has_enhanced = any(
            p.suffix.lower() in {".wav", ".mp3", ".m4a", ".flac"} and p.name != "vo_source.wav"
            for p in work_dir.iterdir()
            if p.is_file()
        )
        if not has_enhanced:
            candidates.append("vo_source.wav")
        for name in candidates:
            p = work_dir / name
            if p.is_file():
                files.append(p)
        return files

    final_mp4 = work_dir / f"hasil_{slug}.mp4"
    if final_mp4.is_file():
        files.append(final_mp4)
    else:
        for alt in sorted(work_dir.glob("hasil_*.mp4")):
            files.append(alt)
            break

    for thumb_name in ("thumbnail.jpg", "thumbnail.png"):
        tp = work_dir / thumb_name
        if tp.is_file():
            files.append(tp)
            break

    for extra in ("QC_REPORT.txt", "HMS_RENDER_HANDOFF.json", "sub_final.srt"):
        ep = work_dir / extra
        if ep.is_file():
            files.append(ep)

    return files


def upload_clean_outputs(files: list[Path]) -> int:
    rel = get_release()
    existing_assets = {a["name"]: a["id"] for a in rel.get("assets", [])}
    uploaded_count = 0

    for file_path in files:
        asset_name = f"output__{file_path.name}"
        if asset_name in existing_assets:
            requests.delete(
                f"{API_BASE}/releases/assets/{existing_assets[asset_name]}",
                headers=HEADERS,
                timeout=30,
            )

        ctype, _ = mimetypes.guess_type(str(file_path))
        up_headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": ctype or "application/octet-stream",
        }
        with open(file_path, "rb") as f:
            res = requests.post(
                f"{UPLOAD_BASE}/releases/{RELEASE_ID}/assets",
                headers=up_headers,
                params={"name": asset_name},
                data=f,
                timeout=600,
            )
            res.raise_for_status()

        uploaded_count += 1
        print(f"Unggah hasil bersih: {asset_name}", flush=True)

    return uploaded_count


def main():
    slug = f"job-{RELEASE_ID}"
    work_dir = PROYEK_DIR / slug

    try:
        update_status("rendering", "download", "Mengunduh bahan proyek dari GitHub Draft Release...")
        download_inputs(work_dir)

        update_status("rendering", "doctor", "Memeriksa kesiapan engine Hybrid Motion Studio...")
        run_cli("doctor")

        scene_plan = work_dir / "scene_plan.json"
        if scene_plan.is_file():
            try:
                plan_data = json.loads(scene_plan.read_text(encoding="utf-8"))
                plan_slug = sanitize_slug(str(plan_data.get("slug") or ""))
                if plan_slug and plan_slug != slug:
                    new_dir = PROYEK_DIR / plan_slug
                    if new_dir.exists():
                        shutil.rmtree(new_dir)
                    shutil.move(str(work_dir), str(new_dir))
                    slug = plan_slug
                    work_dir = new_dir
                    scene_plan = work_dir / "scene_plan.json"
                    print(f"Menyelaraskan slug proyek sesuai scene_plan.json: {slug}", flush=True)
            except Exception as exc:
                print(f"Catatan pembacaan slug scene_plan.json: {exc}", flush=True)

        video_exts = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
        raw_videos = [
            p for p in work_dir.iterdir()
            if p.is_file() and p.suffix.lower() in video_exts and not p.name.endswith("_siap.mp4")
        ]
        ready_video = work_dir / f"{slug}_siap.mp4"
        if raw_videos and not ready_video.is_file():
            update_status("rendering", "siapkan", "Menormalkan rasio & frame rate video sumber...")
            run_cli("siapkan", slug)

        if not scene_plan.is_file():
            update_status("rendering", "handoff", "Menyusun paket Handoff untuk AI Director...")
            run_cli("handoff", slug)
            clean_files = collect_clean_outputs(slug, work_dir, "handoff")
            count = upload_clean_outputs(clean_files)
            if count == 0:
                raise RuntimeError("Tahap Handoff selesai, tetapi file handoff tidak ditemukan.")
            delete_input_assets()
            update_status(
                "completed",
                "handoff",
                f"Paket Handoff siap ({count} file bersih)! Bahan mentah otomatis dibersihkan.",
            )
            return

        update_status("rendering", "cek", "Memvalidasi skema & tata letak scene_plan.json...")
        run_cli("cek", slug)

        update_status("rendering", "render", "Merender video 9:16, audio, subtitle & thumbnail...")
        run_cli("render", slug)

        clean_files = collect_clean_outputs(slug, work_dir, "hasil")
        update_status("rendering", "upload", "Mengunggah hasil video bersih ke penyimpanan rilis...")
        count = upload_clean_outputs(clean_files)
        if count == 0:
            raise RuntimeError("Render selesai, tetapi tidak ditemukan file hasil output.")

        removed = delete_input_assets()
        update_status(
            "completed",
            "render",
            f"Selesai! {count} file bersih siap diunduh ({removed} file bahan mentah otomatis dihapus).",
        )
    except subprocess.CalledProcessError as e:
        update_status(
            "failed",
            "error",
            f"Render berhenti pada tahap engine (kode {e.returncode}). Periksa tab Actions di GitHub.",
        )
        raise
    except Exception as e:
        update_status("failed", "error", f"Terjadi kesalahan: {str(e)}")
        raise


if __name__ == "__main__":
    main()
