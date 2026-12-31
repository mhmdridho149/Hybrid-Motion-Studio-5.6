#!/usr/bin/env python3
"""Create compact, deterministic handoff reports between laptop and Claude."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any


def _write_json(path: Path, data: dict[str, Any]):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _probe_details(video: Path) -> dict[str, Any]:
    import subprocess
    p = subprocess.run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-print_format", "json", str(video)
    ], capture_output=True, text=True, errors="replace")
    if p.returncode:
        return {"probe_error": p.stderr.strip() or "ffprobe failed"}
    try:
        raw = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"probe_error": "ffprobe returned invalid JSON"}
    streams = raw.get("streams", [])
    v = next((x for x in streams if x.get("codec_type") == "video"), {})
    a = next((x for x in streams if x.get("codec_type") == "audio"), {})
    fmt = raw.get("format", {})
    def rate(value):
        try:
            n, d = str(value).split("/", 1)
            return round(float(n) / float(d), 4) if float(d) else None
        except Exception:
            try: return round(float(value), 4)
            except Exception: return None
    try: duration = round(float(fmt.get("duration")), 4)
    except Exception: duration = None
    return {
        "duration_s": duration,
        "width": v.get("width"), "height": v.get("height"),
        "fps": rate(v.get("avg_frame_rate") or v.get("r_frame_rate")),
        "video_codec": v.get("codec_name"), "pixel_format": v.get("pix_fmt"),
        "audio_codec": a.get("codec_name"), "audio_sample_rate": int(a["sample_rate"]) if str(a.get("sample_rate", "")).isdigit() else None,
        "audio_channels": a.get("channels"),
        "size_bytes": video.stat().st_size if video.is_file() else None,
    }


def _duration(video: Path) -> float | None:
    return _probe_details(video).get("duration_s")


def pre_render(folder: Path, slug: str) -> dict[str, Any]:
    folder = Path(folder)
    from media_analyzer import analisis
    from voice_marker import analyze as analyze_markers
    from media_discovery import discover
    found = discover(folder)
    ready = folder / f"{slug}_siap.mp4"
    video = ready if ready.is_file() else folder / found["video"]
    media = analisis(video)
    media["berkas"] = video.name
    srt = (folder / found["transcript"]) if found.get("transcript") else None
    words = (folder / found["words"]) if found.get("words") else None
    words_ok = bool(words and words.is_file())
    transcript: dict[str, Any] = {
        "srt": srt.name if srt else None,
        "word_level_sidecar": words.name if words_ok else None,
        "word_level_available": words_ok,
        "voice_marker": None,
    }
    if srt and media.get("durasi"):
        try:
            markers = analyze_markers(srt, float(media["durasi"]), [])
            transcript["voice_marker"] = {
                "detected": bool(markers.get("has_markers")),
                "precision": markers.get("precision"),
                "event_count": len(markers.get("events", [])),
                "events": [{"action": e["action"], "phrase": e["phrase"], "start_s": round(e["start"], 3),
                            "end_s": round(e["end"], 3)} for e in markers.get("events", [])],
                "keep_segments_source_timeline": [[round(a, 3), round(b, 3)] for a, b in markers.get("keep", [])],
                "kept_duration_s": round(sum(b-a for a, b in markers.get("keep", [])), 3),
                "warnings": markers.get("warnings", []),
            }
        except Exception as exc:
            transcript["voice_marker"] = {"error": str(exc)}
    audio_report_path = folder / "AUDIO_SYNC_REPORT.json"
    audio_report = json.loads(audio_report_path.read_text(encoding="utf-8")) if audio_report_path.is_file() else None
    candidates = [folder / f"{slug}_kandidat_thumb.jpg", folder / f"{slug}_contact_sheet.jpg", folder / "contact_sheet.jpg"]
    contact = next((p.name for p in candidates if p.is_file()), None)
    supporting = ["HMS_TO_CLAUDE.json"]
    if srt: supporting.append(srt.name)
    # .words.json sengaja tidak dilampirkan: hemat token; engine sendiri yang menyinkronkan kata.
    if contact: supporting.append(contact)
    if (folder / "naskah_final.md").is_file(): supporting.append("naskah_final.md")
    for report_name in ("AUDIO_SYNC_REPORT.json", "MEDIA_REPORT.json"):
        if (folder / report_name).is_file(): supporting.append(report_name)
    data = {
        "contract": "HMS_TO_CLAUDE/2.0",
        "stage": "pre_render_creative_direction",
        "workflow": "5.6",
        "project": {"slug": slug, "timeline": "original source-video timeline", "duration_s": media.get("durasi"),
                    "fps_source": media.get("fps"), "output_profile": {"width": 1080, "height": 1920, "fps": 30}},
        "discovery": found,
        "media": media,
        "audio": {"enhanced_audio": found.get("enhanced_audio"),
                  "enhanced_available": bool(found.get("enhanced_audio")),
                  "embedded_video_audio": found.get("has_embedded_audio"),
                  "sync": found.get("sync"), "report": audio_report},
        "transcript": transcript,
        "visual_reference": {"contact_sheet": contact},
        "claude_input_files": supporting,
        "claude_task": [
            "Spot-check only meaningful transcript errors against the approved narration; do not rewrite the full transcript or recalculate timestamps.",
            "Treat marker phrases as edit controls, not narration; use keep_segments_source_timeline exactly as supplied and do not recompute it.",
            "Create scene_plan.json version \"5.6\" (versi 6) with scene timestamps on the original source-video timeline, placing content only inside supplied KEEP ranges.",
            "Choose visual modes, Z-space composition, subject motion/frame, FX/MG/particles/SFX, and thumbnail layout; write explicit coordinates and zona_teks for every scene (the engine only executes).",
            "Use the local asset catalog; do not recreate library components as long custom SVG.",
        ],
        "local_authority": "Laptop is the source of truth for media durations, word timestamps, marker ranges, render, and QC.",
    }
    _write_json(folder / "HMS_TO_CLAUDE.json", data)
    lines = ["# HMS → Claude: Creative Handoff", "", f"- Project: `{slug}`", f"- Workflow: v5.6 (auto-discovery)", f"- Timeline duration: `{media.get('durasi', 'n/a')}` s",
             f"- Source video: `{video.name}`", f"- Enhanced audio: `{found.get('enhanced_audio') or 'embedded video audio'}`", f"- Transcript: `{srt.name if srt else 'not supplied'}`",
             f"- Word-level sidecar: `{words.name if words_ok else 'not available'}`", f"- Contact sheet: `{contact or 'not available'}`", "",
             "## Hasil teknis penting", "", f"- Video: {media.get('lebar')}×{media.get('tinggi')} @ {media.get('fps')} fps",
             f"- Peringatan media: {len(media.get('peringatan', []))}", f"- Voice marker: {transcript.get('voice_marker')}", "",
             "## File yang dikirim ke Claude", ""]
    lines += [f"- `{name}`" for name in supporting]
    lines += ["", "## Batas tanggung jawab", "", "Claude membuat keputusan kreatif dan scene_plan. Laptop menghitung timestamp marker, memvalidasi, memproses media, dan merender. Jangan menghitung ulang marker secara manual.", ""]
    (folder / "HMS_TO_CLAUDE.md").write_text("\n".join(lines), encoding="utf-8")
    return data


def _find_srt(folder: Path, slug: str | None) -> Path | None:
    """Cari subtitle final/sumber tanpa nama baku (v5.4)."""
    candidates = [folder / "sub_final.srt", folder / "sub.srt"]
    if slug:
        candidates.append(folder / f"{slug}.srt")
    for p in candidates:
        if p.is_file():
            return p
    try:
        from media_discovery import discover
        found = discover(folder)
        if found.get("transcript"):
            return folder / found["transcript"]
    except SystemExit:
        pass
    return None


def _audio_source_label(folder: Path) -> str:
    """Label sumber audio untuk handoff pasca-render (v5.4)."""
    try:
        from media_discovery import discover
        found = discover(folder)
        if found.get("enhanced_audio"):
            return found["enhanced_audio"]
    except SystemExit:
        pass
    return "video_audio_fallback"


def post_render(folder: Path, output: Path, plan: dict, thumbnail: Path | None = None) -> dict[str, Any]:
    folder, output = Path(folder), Path(output)
    marker_path = folder / "VOICE_MARKERS_REPORT.json"
    marker_report = json.loads(marker_path.read_text(encoding="utf-8")) if marker_path.is_file() else None
    srt = _find_srt(folder, plan.get("slug"))
    bgm = plan.get("musik")
    license_text = None
    if bgm:
        options = [folder / bgm, Path(__file__).resolve().parent.parent / "assets" / "bgm" / bgm]
        for item in options:
            sidecar = item.with_suffix(item.suffix + ".LICENSE.txt")
            if sidecar.is_file():
                license_text = sidecar.read_text(encoding="utf-8", errors="replace").strip()
                break
    qc_path = output.parent / "QC_REPORT.txt"
    qc_text = qc_path.read_text(encoding="utf-8", errors="replace") if qc_path.is_file() else ""
    qc_status = "PASS" if qc_text.startswith("QC: LOLOS") else ("FAIL" if qc_text.startswith("QC: GAGAL") else "NOT_RUN")
    actual = _probe_details(output) if output.is_file() else {}
    data = {
        "contract": "HMS_RENDER_HANDOFF/2.0",
        "stage": "post_render_qc_handoff",
        "workflow": "5.6",
        "project": {"slug": plan.get("slug"), "theme": plan.get("tema"), "pillar": plan.get("pilar"),
                    "keywords": plan.get("kata_kunci", []), "source_duration_s": plan.get("durasi")},
        "render": {"file": output.name, "exists": output.is_file(), **actual,
                   "codec_target": "H.264/AAC", "qc_status": qc_status,
                   "qc_report": str(qc_path.name) if qc_path.is_file() else None,
                   "qc_summary": [line for line in qc_text.splitlines() if line.startswith("[FAIL]") or line.startswith("[WARN]")]},
        "creative": {"scene_titles": [s.get("judul", "") for s in plan.get("adegan", []) if s.get("judul")],
                     "thumbnail": Path(thumbnail).name if thumbnail and Path(thumbnail).is_file() else None,
                     "scene_plan": "scene_plan.json"},
        "audio": {"voice_source": _audio_source_label(folder),
                  "subtitle": srt.name if srt else None, "voice_marker_report": "VOICE_MARKERS_REPORT.json" if marker_report else None,
                  "bgm": bgm, "bgm_license_record": license_text},
        "composition_report": "LAPORAN_KOMPOSISI.json" if (folder/"LAPORAN_KOMPOSISI.json").is_file() else None,
        "publication_inputs": [name for name in ("naskah_final.md", "scene_plan.json", srt.name if srt else None,
                                                  "LAPORAN_KOMPOSISI.json" if (folder/"LAPORAN_KOMPOSISI.json").is_file() else None,
                                                  "VOICE_MARKERS_REPORT.json" if marker_report else None,
                                                  "AUDIO_SYNC_REPORT.json" if (folder/"AUDIO_SYNC_REPORT.json").is_file() else None)
                               if name and (folder/name).is_file()],
        "publication_output": "paket_publikasi.md",
        "instruction": ("QC failed: do not prepare publication copy; diagnose QC_REPORT.txt first." if qc_status == "FAIL" else
                        "QC not run: do not treat this render as approved for publication." if qc_status == "NOT_RUN" else
                        "Claude creates final publication copy. This report contains factual render metadata only; use the approved narration and final subtitle for claims."),
    }
    _write_json(folder / "HMS_RENDER_HANDOFF.json", data)
    lines = ["# HMS Render Handoff", "", f"- Output: `{output.name}`", f"- Duration: `{data['render'].get('duration_s')}` s",
             f"- Resolution: `{data['render'].get('width')}×{data['render'].get('height')}` @ {data['render'].get('fps')} fps",
             f"- Codec: `{data['render'].get('video_codec')}/{data['render'].get('audio_codec')}`",
             f"- QC: **{qc_status}**", f"- Subtitle: `{srt.name if srt else 'none'}`",
             f"- Thumbnail: `{data['creative']['thumbnail'] or 'none'}`", f"- BGM: `{bgm or 'none'}`", "",
             "## File yang diperlukan untuk Claude", ""]
    if data["render"].get("qc_summary"):
        lines += ["## Peringatan QC", ""] + [f"- {item}" for item in data["render"]["qc_summary"]] + [""]
    lines += [f"- `{name}`" for name in data["publication_inputs"]]
    lines += ["", ("QC belum lolos. Jangan menyusun paket publikasi sebelum masalah QC diperbaiki dan render ulang." if qc_status != "PASS" else "QC lolos. Claude dapat menyusun `paket_publikasi.md` berdasarkan naskah final, subtitle akhir, dan fakta render ini."), "", "Mesin lokal tidak membuat judul/caption/hashtag agar tidak terjadi duplikasi dan copy generik.", ""]
    (folder / "HMS_RENDER_HANDOFF.md").write_text("\n".join(lines), encoding="utf-8")
    return data
