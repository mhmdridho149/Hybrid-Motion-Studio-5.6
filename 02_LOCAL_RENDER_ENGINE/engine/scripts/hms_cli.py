#!/usr/bin/env python3
"""Hybrid Motion Studio local command line. All renders run on this computer."""
from __future__ import annotations
import re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "engine"
SCRIPTS = ENGINE / "scripts"
sys.path.insert(0, str(SCRIPTS))


def call(*cmd, cwd=None):
    cmd = [str(x) for x in cmd]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def require_media_tools():
    missing = [name for name in ("ffmpeg", "ffprobe") if not shutil.which(name)]
    if missing:
        raise SystemExit("FFmpeg belum siap. Perintah tidak ditemukan: " + ", ".join(missing) +
                         ". Pasang FFmpeg lalu tambahkan folder bin ke Windows PATH; tutup dan buka ulang terminal.")


def slug_input(argv):
    slug = (argv[0] if argv else input("Nama proyek (contoh: cerita-pagi): ")).strip().strip('"').lower()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+){0,5}", slug):
        raise SystemExit("Nama proyek gunakan huruf kecil, angka, dan tanda hubung saja.")
    return slug


def folder_proyek(slug):
    d = ROOT / "proyek" / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def _media_proyek(d, slug):
    """Auto-discovery v5.4: pilih video sumber dan SRT tanpa nama baku."""
    from media_discovery import discover
    found = discover(d)
    ready = d / f"{slug}_siap.mp4"
    video = ready if ready.is_file() else d / found["video"]
    srt = (d / found["transcript"]) if found.get("transcript") else None
    return video, srt


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def extract_source_audio(raw, target):
    """Ekstrak audio sumber LOSSLESS (PCM 48 kHz stereo) dari rekaman ASLI untuk di-enhance eksternal.

    Tidak melakukan denoise dan tidak menyentuh alur render. Ambil dari rekaman asli,
    bukan dari `<slug>_siap.mp4`, agar tidak lewat encode lossy.
    """
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw),
                    "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(target)], check=True)
    return target


def pasang():
    if sys.version_info[:2] != (3, 13):
        raise SystemExit(f"Gunakan Python 3.13 64-bit untuk runtime yang dikunci paket ini; terdeteksi {sys.version.split()[0]}.")
    require_media_tools()
    call(sys.executable, "-m", "pip", "install", "--upgrade", "pip")
    call(sys.executable, "-m", "pip", "install", "-r", ROOT / "requirements.txt")
    call(sys.executable, "-m", "playwright", "install", "chromium")
    call(sys.executable, SCRIPTS / "sfx_synth.py")
    call(sys.executable, SCRIPTS / "generate_assets.py")
    print("\nINSTALASI SELESAI. Render berjalan lokal; akun Kaggle tidak diperlukan.")


def siapkan(slug, d):
    require_media_tools()
    from media_discovery import discover
    found = discover(d)
    raw = d / found["video"]
    print("Auto-discovery:")
    print("  video         :", found["video"])
    print("  audio enhanced:", found.get("enhanced_audio") or "(memakai audio tertanam video)")
    print("  transkrip     :", found.get("transcript") or "(belum ada)")
    print("  words.json    :", found.get("words") or "(belum ada)")
    for w in found.get("warnings", []):
        print("  PERINGATAN    :", w)
    ready = d / f"{slug}_siap.mp4"
    print("Menormalkan video ke 1080x1920/30fps (timeline asli dipertahankan)...")
    from media_analyzer import probe
    meta = probe(raw)
    has_audio = any(x.get("codec_type") == "audio" for x in meta.get("streams", []))
    if not ready.exists() or raw.stat().st_mtime > ready.stat().st_mtime:
        tmp = ready.with_name(ready.stem + ".tmp.mp4")
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,format=yuv420p"
        cmd = ["ffmpeg", "-hide_banner", "-y", "-i", str(raw), "-map", "0:v:0", "-map", "0:a?", "-vf", vf,
               "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-threads", "2"]
        if has_audio:
            cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        else:
            cmd += ["-an"]
        cmd += ["-movflags", "+faststart", str(tmp)]
        call(*cmd)
        tmp.replace(ready)
    else:
        print(f"Siap pakai: {ready.name} (sumber belum berubah).")
    dur = duration(ready)
    (d / "DURASI.txt").write_text(f"DURASI={dur:.3f}\n", encoding="utf-8")
    # Ekstraksi audio sumber lossless dari rekaman asli (untuk di-enhance eksternal, v5.4).
    vo_source = d / "vo_source.wav"
    source_audio = {"file": None, "extracted": False,
                    "note": "lossless PCM 48 kHz stereo dari rekaman asli, untuk enhance eksternal (bukan hasil render)"}
    if has_audio:
        sumber = raw
        if found["video"].lower().endswith("_siap.mp4"):
            print("PERINGATAN: hanya ditemukan video yang sudah dinormalkan; audio sumber diekstrak dari file itu (sedikit lossy).")
        if not vo_source.exists() or sumber.stat().st_mtime > vo_source.stat().st_mtime:
            print("Mengekstrak audio sumber lossless -> vo_source.wav (48 kHz PCM, untuk enhance eksternal)...")
            extract_source_audio(sumber, vo_source)
            source_audio["extracted"] = True
        vo_source_dur = duration(vo_source)
        source_audio.update(file=vo_source.name, duration_s=round(vo_source_dur, 4),
                            output_48k_pcm=True, channels=2)
        print("Audio sumber siap:", vo_source.name, "-> enhance di alat eksternal (nama bebas, disarankan memuat 'enhanced'/'clean').")
    else:
        print("CATATAN: rekaman tidak memiliki track audio; tidak ada vo_source.wav. Sediakan audio bersih dari sumber terpisah.")
    # Verifikasi audio enhanced terhadap timeline (tanpa denoise internal, v5.4).
    import audio_sync
    audio_path = (d / found["enhanced_audio"]) if found.get("enhanced_audio") else None
    sync = audio_sync.verifikasi(ready, audio_path, d)
    print("Audio:", sync["status"], "|", sync["note"])
    media_report = {"workflow": "5.6", "video": ready.name, "source_video": found["video"],
                    "duration_s": round(dur, 3), "has_audio": has_audio, "discovery": found,
                    "source_audio": source_audio, "audio_sync": sync,
                    "timeline": "original source-video timeline (normalized, no speed change)"}
    import json
    (d / "MEDIA_REPORT.json").write_text(json.dumps(media_report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Setelah transkrip (.srt) dan sidecar .words.json tersedia, jalankan 1b_buat_handoff.bat.")
    frame(slug, d, "")


def frame(slug, d, target_line=None):
    from PIL import Image, ImageDraw, ImageFont
    video = d / f"{slug}_siap.mp4"
    if not video.is_file():
        raise SystemExit("Jalankan 1_siapkan.bat terlebih dahulu.")
    if target_line is None:
        target_line = input("Titik TARGET=00:04,00:23 (Enter = grid merata): ")
    points = [int(m) * 60 + int(s) for m, s in re.findall(r"(\d{1,2}):(\d\d)", target_line)][:4]
    dur = duration(video)
    times = [x + off for x in points for off in (-.4, 0, .4)] if points else [dur * (i + .5) / 9 for i in range(9)]
    times = [min(max(0, t), max(.05, dur - .05)) for t in times]
    cols, cell_w, cell_h = 3, 360, 640
    sheet = Image.new("RGB", (cols * cell_w, ((len(times) + cols - 1) // cols) * cell_h), "#151515")
    font_path = ENGINE / "assets" / "fonts" / "Inter-ExtraBold.otf"
    try: font = ImageFont.truetype(str(font_path), 28)
    except Exception: font = ImageFont.load_default()
    with tempfile.TemporaryDirectory() as tmpdir:
        for i, t in enumerate(times):
            shot = Path(tmpdir) / f"{i}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                            "-vf", f"scale={cell_w}:{cell_h}:force_original_aspect_ratio=increase,crop={cell_w}:{cell_h}",
                            "-q:v", "3", "-pix_fmt", "yuvj420p", str(shot)], check=True)
            im = Image.open(shot).convert("RGB")
            ImageDraw.Draw(im).text((12, 12), f"{t:.1f}s", font=font, fill="white", stroke_width=3, stroke_fill="black")
            sheet.paste(im, ((i % cols) * cell_w, (i // cols) * cell_h))
    out = d / f"{slug}_kandidat_thumb.jpg"
    sheet.save(out, quality=84)
    print("Grid frame:", out)


def cek(slug, d):
    import rencana
    p = rencana.muat_valid(d / "scene_plan.json", d)
    print(f"scene_plan valid: {len(p['adegan'])} adegan, {p['durasi']:.2f} detik, versi {p['versi']}.")
    # Check timebase and file presence without invoking the renderer.
    video, srt = _media_proyek(d, slug)
    if video.exists() and abs(duration(video) - p["durasi"]) > 1.5 / 30:
        print("PERINGATAN: durasi video dan scene_plan berbeda lebih dari 1,5 frame; render akan ditolak.")
    if not srt:
        print("CATATAN: subtitle belum ada (dibutuhkan untuk render final jika ingin subtitle tertanam).")
    else:
        import voice_marker
        try:
            vr = voice_marker.analyze(srt, float(p["durasi"]), p.get("potong", []))
            if vr.get("has_markers"):
                print(f'VOICE MARKER: {len(vr["events"])} perintah terdeteksi; {len(vr["keep"])} klip akan dipertahankan; durasi gabungan {sum(b-a for a,b in vr["keep"]):.2f} detik.')
                for warning in vr["warnings"]: print("PERINGATAN VOICE MARKER:", warning)
                print("Pratinjau/Render akan membuat sub_final.srt dan VOICE_MARKERS_REPORT.md otomatis.")
            else:
                print("VOICE MARKER: tidak ditemukan; video memakai alur pemotongan biasa.")
        except ValueError as exc:
            raise SystemExit(str(exc))
    try:   # perkiraan tata letak (zona aman + anti-tabrakan tanpa matte)
        import copy, render_job, visual_director
        if not render_job.periksa_zona(visual_director.apply(copy.deepcopy(p)), d):
            print("zona aman: OK")
    except Exception as exc:
        print("CATATAN: perkiraan tata letak dilewati:", exc)
    print("VALIDASI SELESAI.")


def marker(slug, d):
    import voice_marker, rencana
    plan = rencana.muat_valid(d / "scene_plan.json", d)
    _, srt = _media_proyek(d, slug)
    if not srt:
        raise SystemExit("SRT belum ditemukan. Sertakan file .srt (nama bebas) di folder proyek.")
    try:
        result = voice_marker.analyze(srt, float(plan["durasi"]), plan.get("potong", []))
    except ValueError as exc:
        raise SystemExit(str(exc))
    if not result.get("has_markers"):
        print("Tidak ada voice marker. Tidak ada file yang diubah.")
        return 0
    voice_marker.write_outputs(result, d, srt)
    print(f'VOICE MARKER: {len(result["events"])} perintah; {len(result["keep"])} klip valid; total {sum(b-a for a,b in result["keep"]):.2f}s.')
    print("Rincian: VOICE_MARKERS_REPORT.md | Subtitle akhir: sub_final.srt")
    for warning in result["warnings"]: print("PERINGATAN:", warning)
    return 0


def handoff(slug, d):
    import handoff_engine
    handoff_engine.pre_render(d, slug)
    print("Handoff kreatif siap:", d / "HMS_TO_CLAUDE.md")
    print("JSON ringkas:", d / "HMS_TO_CLAUDE.json")
    print("Lampirkan file yang tercantum pada claude_input_files saat meminta scene_plan.")
    return 0


def pratinjau(slug, d):
    require_media_tools()
    import render_job
    out = d / f"pratinjau_{slug}.mp4"
    render_job.render(d, keluar=out, preview_video=True)
    print("Pratinjau cepat:", out)


def render(slug, d):
    require_media_tools()
    import render_job, qc_engine, handoff_engine, rencana
    out = render_job.render(d)
    gagal = qc_engine.periksa(d, out)
    plan = rencana.muat_valid(d / "scene_plan.json", d)
    thumb = out.parent / "thumbnail.jpg"
    try:
        handoff = handoff_engine.post_render(d, out, plan, thumb if thumb.is_file() else None)
        print("Handoff pasca-render:", d / "HMS_RENDER_HANDOFF.json")
        print("Status QC dalam handoff:", handoff.get("render", {}).get("qc_status", "unknown"))
    except Exception as exc:
        print("PERINGATAN: handoff pasca-render gagal:", exc)
        if not gagal:
            gagal = 1
    return 1 if gagal else 0



def doctor():
    import importlib.util, platform
    print("Hybrid Motion Studio Production 5.6 — Render Diagnostics")
    print("Python:",sys.version.split()[0],"|",platform.platform())
    failures = []
    if sys.version_info[:2] != (3, 13):
        failures.append("Runtime harus Python 3.13.")
    for name,mod in (("FFmpeg","ffmpeg"),("FFprobe","ffprobe")):
        found = shutil.which(mod)
        print(f"{name}:", found or "MISSING")
        if not found: failures.append(f"{name} tidak ditemukan di PATH.")
    print("Node.js:",shutil.which("node") or "opsional/tidak ditemukan")
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        filters = subprocess.run([ffmpeg_path, "-hide_banner", "-filters"], capture_output=True,
                                 text=True, errors="replace")
        filter_text = filters.stdout + filters.stderr
        for required_filter in ("subtitles", "loudnorm"):
            ok = required_filter in filter_text
            print(f"FFmpeg filter {required_filter}:", "OK" if ok else "MISSING")
            if not ok: failures.append(f"Build FFmpeg tidak menyediakan filter {required_filter}. Gunakan build full dengan libass.")
        print("FFmpeg filter sidechaincompress:", "OK" if "sidechaincompress" in filter_text else "opsional; engine punya fallback ducking")
    for mod in ("numpy","cv2","PIL","playwright"):
        ok = importlib.util.find_spec(mod) is not None
        print(f"{mod}:","OK" if ok else "MISSING")
        if not ok: failures.append(f"Modul Python {mod} belum terpasang.")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            exe=Path(pw.chromium.executable_path)
            print("Chromium Playwright:", "OK" if exe.is_file() else f"MISSING: {exe}")
            if not exe.is_file(): failures.append("Chromium Playwright belum dipasang; jalankan python -m playwright install chromium.")
    except Exception as exc:
        print("Chromium Playwright:", f"ERROR ({exc})")
        failures.append("Runtime Playwright tidak dapat dijalankan.")
    print("Matting ONNX:", "TERPASANG" if importlib.util.find_spec("onnxruntime") else "opsional; bukan syarat render dasar")
    print("rembg:", "TERPASANG" if importlib.util.find_spec("rembg") else "opsional; bukan syarat render dasar")
    if failures:
        print("\\nDIAGNOSTIK GAGAL:")
        for item in failures: print(" -",item)
        return 1
    print("\\nDIAGNOSTIK LULUS: dependensi inti render terdeteksi.")
    return 0

def main():
    args = sys.argv[1:]
    cmd = args.pop(0) if args else ""
    if cmd == "doctor":
        return doctor()
    if cmd == "pasang":
        return pasang()
    if cmd not in {"pasang", "doctor", "siapkan", "frame", "cek", "marker", "handoff", "pratinjau", "render", "qc", "discover"}:
        print("Hybrid Motion Studio — workflow lokal\nPerintah: pasang | doctor | discover | siapkan | frame | cek | marker | handoff | pratinjau | render | qc [slug]")
        return 2
    slug = slug_input(args)
    d = folder_proyek(slug)
    if cmd == "discover":
        import media_discovery, json
        print(json.dumps(media_discovery.discover(d), ensure_ascii=False, indent=2))
        return 0
    if cmd == "siapkan": return siapkan(slug, d)
    if cmd == "frame": return frame(slug, d)
    if cmd == "cek": return cek(slug, d)
    if cmd == "marker": return marker(slug, d)
    if cmd == "handoff": return handoff(slug, d)
    if cmd == "pratinjau": return pratinjau(slug, d)
    if cmd == "render": return render(slug, d)
    if cmd == "qc":
        import qc_engine
        return qc_engine.periksa(d)


if __name__ == "__main__":
    try:
        sys.exit(main() or 0)
    except subprocess.CalledProcessError as ex:
        sys.exit(f"Perintah gagal ({Path(str(ex.cmd[0])).name}); periksa pesan FFmpeg/instalasi di atas.")
    except KeyboardInterrupt:
        sys.exit("Dihentikan pengguna. Berkas hasil sebelumnya tetap dipertahankan.")
