#!/usr/bin/env python3
"""Periksa rekaman sebelum produksi. Pakai: python media_analyzer.py video.mp4 [--json hasil.json]"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path


def jalankan(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=600)
    except FileNotFoundError:
        sys.exit(f"{cmd[0]} tidak ditemukan. Pasang FFmpeg dan tambahkan ke PATH.")


def probe(jalur):
    if not Path(jalur).is_file():
        sys.exit(f"Berkas tidak ditemukan: {jalur}")
    r = jalankan(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(jalur)])
    if r.returncode:
        sys.exit(f"Berkas rusak atau format tidak didukung: {jalur}\n{r.stderr.strip()}")
    return json.loads(r.stdout)


def rasio(s):
    a, _, b = (s or "0/1").partition("/")
    return float(a) / float(b or 1) if float(b or 1) else 0.0


def analisis(jalur):
    d = probe(jalur)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    h = {"berkas": str(jalur), "galat": [], "peringatan": []}
    if not v:
        h["galat"].append("tidak ada stream video")
        return h
    rot = int(float(next((x["rotation"] for x in v.get("side_data_list", []) if "rotation" in x), v.get("tags", {}).get("rotate", 0))))
    w, t = (v["height"], v["width"]) if rot % 180 else (v["width"], v["height"])
    h.update(durasi=float(d["format"].get("duration", 0)), lebar=w, tinggi=t, rotasi=rot, codec=v.get("codec_name"),
             fps=round(rasio(v.get("avg_frame_rate")), 3), audio=bool(a))
    if abs(rasio(v.get("r_frame_rate")) - rasio(v.get("avg_frame_rate"))) > .05:
        h["peringatan"].append("frame rate variabel (VFR): akan dijadikan 30 fps tetap")
    if v.get("color_transfer") in ("arib-std-b67", "smpte2084"):
        h["peringatan"].append("video HDR: warna bisa pucat; matikan HDR di kamera lalu rekam ulang bila perlu")
    if w > t:
        h["peringatan"].append("rekaman mendatar: tepi kiri-kanan akan terpotong ke 9:16")
    if min(w, t) < 720:
        h["peringatan"].append("resolusi di bawah 720p: hasil akan lunak")
    if not a:
        h["galat"].append("tidak ada audio: rekam ulang dengan mikrofon aktif")
        return h
    log = jalankan(["ffmpeg", "-hide_banner", "-nostats", "-i", str(jalur), "-vn", "-af",
                    "silencedetect=noise=-35dB:d=0.7,ebur128=peak=true", "-f", "null", "-"]).stderr
    ringkas = log.split("Summary:")[-1]
    for kunci, pola in (("lufs", r"I:\s+(-?[\d.]+) LUFS"), ("true_peak", r"Peak:\s+(-?[\d.]+|-inf) dBFS")):
        m = re.search(pola, ringkas)
        h[kunci] = float(m.group(1)) if m else None
    h["hening"] = [[float(x), float(y)] for x, y in zip(re.findall(r"silence_start: ([\d.]+)", log), re.findall(r"silence_end: ([\d.]+)", log))]
    if h["lufs"] is not None and h["lufs"] < -30:
        h["peringatan"].append(f"suara sangat pelan ({h['lufs']} LUFS): normalisasi akan ikut menaikkan derau")
    if h["true_peak"] is not None and h["true_peak"] > -0.1:
        h["peringatan"].append("audio rekaman menyentuh batas (kemungkinan pecah)")
    return h


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("video")
    a.add_argument("--json")
    g = a.parse_args()
    hasil = json.dumps(analisis(g.video), indent=1, ensure_ascii=False)
    if g.json:
        Path(g.json).write_text(hasil, encoding="utf-8")
    print(hasil)
    sys.exit(1 if json.loads(hasil)["galat"] else 0)
