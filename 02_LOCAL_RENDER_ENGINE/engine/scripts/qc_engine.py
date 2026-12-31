#!/usr/bin/env python3
"""QC video final. Pakai: python qc_engine.py <folder_proyek> [hasil.mp4]
Menulis QC_REPORT.txt di folder video. Kode keluar 1 bila ada FAIL."""
import re, sys
from pathlib import Path
import konfig, rencana as R, voice_marker
from media_analyzer import probe, rasio, jalankan


def qc(video, plan, prof):
    baris = []

    def uji(ok, nama, nyata, harap, gagal="FAIL"):
        baris.append(f"[{'PASS' if ok else gagal}] {nama}: {nyata} (harapan: {harap})")

    d = probe(video)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    uji(bool(v and a), "stream video+audio", "ada" if v and a else "tidak lengkap", "ada")
    if not (v and a):
        return baris
    lebar = prof["ekspor"]["lebar"]
    uji((v["width"], v["height"]) == (lebar, lebar * 16 // 9), "resolusi", f"{v['width']}x{v['height']}", f"{lebar}x{lebar * 16 // 9}")
    fps = rasio(v.get("avg_frame_rate"))
    uji(abs(fps - 30) < .05, "frame rate", f"{fps:.2f}", "30")
    uji((v["codec_name"], v["pix_fmt"], a["codec_name"]) == ("h264", "yuv420p", "aac"), "codec", f"{v['codec_name']} {v['pix_fmt']} {a['codec_name']}", "h264 yuv420p aac")
    dur, target = float(d["format"]["duration"]), R.geser(plan["durasi"], R.bulatkan(plan.get("potong", [])))
    uji(abs(dur - target) <= .25, "durasi", f"{dur:.2f}", f"{target:.2f}")
    log = jalankan(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-an", "-vf", "blackdetect=d=0.2:pix_th=0.04,freezedetect=n=-60dB:d=2", "-f", "null", "-"]).stderr
    hitam, beku = re.findall(r"black_start:([\d.]+)", log), re.findall(r"freeze_start: ([\d.]+)", log)
    uji(not hitam, "frame hitam", ", ".join(hitam) or "tidak ada", "tidak ada", "WARN")
    uji(not beku, "frame beku > 2 dtk", ", ".join(beku) or "tidak ada", "tidak ada", "WARN")
    s = jalankan(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr.split("Summary:")[-1]
    i, tp = re.search(r"I:\s+(-?[\d.]+) LUFS", s), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s)
    i, tp = float(i.group(1)) if i else -99, float(tp.group(1)) if tp else -99
    t = prof["audio"]["lufs_vokal"]
    uji(i > -50, "audio tidak senyap", f"{i} LUFS", "> -50")
    uji(abs(i - t) <= 2, "loudness", f"{i} LUFS", f"{t} ±2", "WARN")
    uji(tp <= 0, "true peak", f"{tp} dBTP", "<= 0")
    return baris


def _cari_srt(folder, slug):
    """Auto-discovery v5.4: cari SRT tanpa nama baku."""
    for name in ("sub.srt", f"{slug}.srt", "audio.srt"):
        if (folder / name).is_file():
            return folder / name
    try:
        import media_discovery
        found = media_discovery.discover(folder)
        if found.get("transcript"):
            return folder / found["transcript"]
    except SystemExit:
        pass
    return None


def periksa(folder, video=None):
    folder = Path(folder)
    plan = R.muat_valid(folder / "scene_plan.json", cetak=False)
    srt = _cari_srt(folder, plan["slug"])
    if srt:
        try:
            marker_result = voice_marker.analyze(srt, float(plan["durasi"]), plan.get("potong", []))
            if marker_result.get("has_markers"):
                plan = voice_marker.apply_to_plan(plan, marker_result)
        except ValueError as exc:
            print("QC VOICE MARKER: FAIL -", exc)
            return 1
    video = Path(video or folder / f"hasil_{plan['slug']}.mp4")
    baris = qc(video, plan, konfig.muat(folder))
    gagal = sum(x.startswith("[FAIL]") for x in baris)
    isi = f"QC: {'GAGAL' if gagal else 'LOLOS'}\n" + "\n".join(baris) + "\n"
    (video.parent / "QC_REPORT.txt").write_text(isi, encoding="utf-8")
    print(isi)
    return gagal


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(1 if periksa(*sys.argv[1:3]) else 0)
