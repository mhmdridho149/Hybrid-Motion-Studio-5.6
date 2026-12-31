#!/usr/bin/env python3
"""Voice-marker parser and non-destructive clip/subtitle planner for HMS.

Markers are consecutive two-word phrases in the transcript. Times in SRT and
.words.json are always interpreted on the original raw-video timeline.
"""
from __future__ import annotations
import copy, json, math, re
from pathlib import Path
from typing import Any

FPS = 30
TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")
TOKEN_RE = re.compile(r"[\w]+(?:[’'\-][\w]+)*", re.UNICODE)
START_WORDS = {"mulai", "start", "rekam", "rec", "record", "ambil", "take", "action", "aksi"}
CUT_WORDS = {"potong", "cut", "jeda", "cukup"}
DELETE_WORDS = {"hapus", "batal", "batalkan", "cancel", "buang", "ulang", "ulangi", "retake", "redo", "reset"}
END_WORDS = {"selesai", "berhenti", "habis", "tutup", "stop", "finish", "end", "done", "kelar"}
LEAD_SECONDS = 5.0


def _sec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(str(ms).ljust(3, "0")[:3]) / 1000


def _fmt(t: float) -> str:
    ms = max(0, int(round(float(t) * 1000)))
    h, rem = divmod(ms, 3_600_000); m, rem = divmod(rem, 60_000); s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _snap_start(t: float) -> float:
    # Round inward: never retain frames earlier than the +5 s start boundary.
    return math.ceil((t * FPS) - 1e-8) / FPS


def _snap_end(t: float) -> float:
    # Round inward: never retain frames later than the -5 s stop boundary.
    return math.floor((t * FPS) + 1e-8) / FPS


def _norm(s: str) -> str:
    return re.sub(r"[^\w]", "", s, flags=re.UNICODE).casefold()


def parse_srt(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r", "").strip()
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.split("\n")
        for i, line in enumerate(lines):
            match = TIME_RE.search(line)
            if not match:
                continue
            g = match.groups()
            start, end = _sec(*g[:4]), _sec(*g[4:])
            raw = " ".join(lines[i + 1:]).strip()
            raw = re.sub(r"<[^>]*>|\{[^}]*\}", "", raw)
            raw = re.sub(r"\\[Nn]", " ", raw).strip()
            if raw and end > start:
                cues.append({"start": start, "end": end, "text": raw, "tokens": [], "index": len(cues)})
            break
    return cues


def _extract_words_json(path: Path):
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    if isinstance(data, dict):
        data = data.get("words") or data.get("kata") or data.get("results") or data.get("segments")
    if not isinstance(data, list):
        return None
    flat = []
    def flatten(items):
        for item in items:
            if not isinstance(item, dict):
                continue
            nested = item.get("words")
            if isinstance(nested, list):
                flatten(nested); continue
            word = item.get("word", item.get("kata", item.get("text", "")))
            start = item.get("start", item.get("mulai", item.get("start_time")))
            end = item.get("end", item.get("selesai", item.get("end_time")))
            try:
                start, end = float(start), float(end)
            except (TypeError, ValueError):
                continue
            for token in TOKEN_RE.finditer(str(word)):
                flat.append({"word": token.group(), "norm": _norm(token.group()), "start": start, "end": end})
    flatten(data)
    return flat or None


def tokenize(cues: list[dict[str, Any]], srt_path: Path):
    tokens = []
    for cue in cues:
        for match in TOKEN_RE.finditer(cue["text"]):
            row = {"word": match.group(), "norm": _norm(match.group()), "start": cue["start"], "end": cue["end"],
                   "cue": cue["index"], "char_start": match.start(), "char_end": match.end(), "index": len(tokens)}
            cue["tokens"].append(row)
            tokens.append(row)
    precision = "word-level SRT" if tokens and all(len(c["tokens"]) == 1 for c in cues) else "cue-level SRT"
    warnings = []
    words_path = srt_path.with_suffix(".words.json")
    external = _extract_words_json(words_path)
    if external:
        if len(external) == len(tokens) and all(a["norm"] == b["norm"] for a, b in zip(tokens, external)):
            for a, b in zip(tokens, external):
                if b["end"] > b["start"] >= 0:
                    a["start"], a["end"] = b["start"], b["end"]
            precision = "word-level .words.json"
        else:
            warnings.append(".words.json ditemukan tetapi urutan/jumlah katanya tidak cocok dengan SRT; timestamp SRT digunakan.")
    if precision == "cue-level SRT":
        warnings.append("SRT berisi beberapa kata per cue. Marker tetap dikenali, tetapi waktu kata mengikuti batas cue; gunakan SRT satu-kata-per-cue atau pasangan .words.json untuk presisi kata terbaik.")
    return tokens, precision, warnings


def detect(tokens):
    events, marked = [], set()
    i = 0
    while i + 1 < len(tokens):
        first, second = tokens[i], tokens[i + 1]
        if first["norm"] in {"skill", "skil"}:
            verb = second["norm"]
            action = ("start" if verb in START_WORDS else "cut" if verb in CUT_WORDS
                      else "delete" if verb in DELETE_WORDS else "end" if verb in END_WORDS else None)
            # Consecutive transcript tokens define the phrase. Do not impose
            # an arbitrary pause limit; only reject reversed word timestamps.
            ordered_time = second["start"] >= first["start"] - 0.25 and second["end"] >= first["end"] - 0.25
            if action and ordered_time:
                events.append({"action": action, "phrase": f'{first["word"]} {second["word"]}',
                               "start": first["start"], "end": second["end"],
                               "first_index": i, "second_index": i + 1})
                marked.update((i, i + 1)); i += 2; continue
        i += 1
    return events, marked


def complement(intervals, duration):
    out, cursor = [], 0.0
    for a, b in sorted(intervals):
        a, b = max(0.0, a), min(duration, b)
        if a > cursor + 1e-6: out.append([cursor, a])
        cursor = max(cursor, b)
    if cursor < duration - 1e-6: out.append([cursor, duration])
    return out


def intersections(a_list, b_list):
    out = []
    for a, b in a_list:
        for x, y in b_list:
            lo, hi = max(a, x), min(b, y)
            if hi - lo > 0.05: out.append((lo, hi))
    return sorted(out)


def build_intervals(events, duration):
    accepted, warnings, history = [], [], []
    active = None
    opened_any = False
    ended = False
    end_boundary = None
    for ev in events:
        action = ev["action"]
        if ended:
            warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s diabaikan: rekaman sudah ditutup oleh "skill selesai/berhenti".')
            continue
        if action == "start":
            if active is not None:
                warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s diabaikan: masih ada segmen aktif; tutup dengan "skill potong" atau batalkan dengan "skill hapus".')
                continue
            start = _snap_start(ev["end"] + LEAD_SECONDS)
            active = {"marker_start": ev["start"], "marker_end": ev["end"], "record_start": start, "phrase": ev["phrase"]}
            opened_any = True
            history.append({"aksi": "mulai", "frasa": ev["phrase"], "waktu_frasa": [ev["start"], ev["end"]], "mulai_rekam": start})
        elif action == "cut":
            if active is None:
                warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s diabaikan: tidak ada segmen aktif.')
                history.append({"aksi": "potong_diabaikan", "frasa": ev["phrase"], "waktu": ev["start"]})
                continue
            end = _snap_end(ev["start"] - LEAD_SECONDS)
            if end - active["record_start"] >= 0.5:
                accepted.append((active["record_start"], end))
                history.append({"aksi": "segmen_diterima", "mulai": active["record_start"], "selesai": end,
                                "durasi": end - active["record_start"], "pemicu": ev["phrase"]})
            else:
                warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s menutup segmen yang terlalu pendek; segmen dibuang.')
                history.append({"aksi": "segmen_terlalu_pendek", "mulai": active["record_start"], "perintah": ev["start"]})
            active = None
        elif action == "delete":
            if active is None:
                warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s diabaikan: tidak ada segmen aktif untuk dihapus.')
                history.append({"aksi": "hapus_diabaikan", "frasa": ev["phrase"], "waktu": ev["start"]})
            else:
                history.append({"aksi": "segmen_dihapus", "frasa": ev["phrase"],
                                "mundur_dari": ev["end"], "hingga_marker_mulai": active["marker_start"],
                                "rentang_take_dibatalkan": [active["marker_start"], ev["end"]],
                                "titik_mulai_rekam_yang_tidak_dipakai": active["record_start"]})
                active = None
        elif action == "end":
            b = _snap_end(ev["start"] - LEAD_SECONDS)
            if b <= 0:
                warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s terlalu awal: batas akhir sebelum awal video; diabaikan.')
                history.append({"aksi": "akhir_video_diabaikan", "frasa": ev["phrase"], "batas": b})
                continue
            end_boundary = b
            ended = True
            if active is not None:
                if b - active["record_start"] >= 0.5:
                    accepted.append((active["record_start"], b))
                    history.append({"aksi": "segmen_diterima", "mulai": active["record_start"], "selesai": b,
                                    "durasi": b - active["record_start"], "pemicu": ev["phrase"]})
                else:
                    warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s menutup segmen yang terlalu pendek; segmen dibuang.')
                    history.append({"aksi": "segmen_terlalu_pendek", "mulai": active["record_start"], "perintah": ev["start"]})
                active = None
            elif not opened_any and not accepted:
                if b >= 0.5:
                    accepted.append((0.0, b))
                    history.append({"aksi": "segmen_implicit_dari_awal", "mulai": 0.0, "selesai": b, "durasi": b})
                else:
                    warnings.append(f'{ev["phrase"]} pada {ev["start"]:.3f}s: rentang dari awal terlalu pendek; tidak ada segmen.')
            history.append({"aksi": "akhir_video", "frasa": ev["phrase"], "batas_akhir": b,
                            "catatan": "Mulai dari batas ini hingga akhir video dibuang."})
    if active is not None:
        warnings.append(f'Segmen terakhir mulai {active["record_start"]:.3f}s tidak memiliki perintah potong sebelum akhir video; segmen ini dibuang.')
        history.append({"aksi": "segmen_terbuka_di_akhir_dibuang", "mulai": active["record_start"]})
    return accepted, warnings, history, end_boundary


def _clean_text(text: str, cue_tokens, marked_indices):
    spans = [(t["char_start"], t["char_end"]) for t in cue_tokens if t["index"] in marked_indices]
    if not spans:
        return text.strip()
    for a, b in sorted(spans, reverse=True):
        text = text[:a] + " " + text[b:]
    text = re.sub(r"\s+", " ", text).strip()
    # Punctuation-only remnants belong to the spoken marker and are discarded;
    # punctuation on remaining narrative words is preserved.
    if not TOKEN_RE.search(text):
        return ""
    text = re.sub(r"^[,.;:!?…]+\s*", "", text)
    return text.strip()


def _write_srt(cues, path):
    blocks = []
    for i, cue in enumerate(cues, 1):
        if cue["end"] - cue["start"] < 0.03 or not cue["text"].strip():
            continue
        blocks.append(f'{i}\n{_fmt(cue["start"])} --> {_fmt(cue["end"])}\n{cue["text"].strip()}')
    Path(path).write_text(("\n\n".join(blocks) + "\n") if blocks else "", encoding="utf-8")


def _retime_cues(cues, keep, word_precision=False):
    source, final, source_words, final_words, offset = [], [], [], [], 0.0
    for seg_start, seg_end in keep:
        for cue in cues:
            if word_precision and cue.get("words"):
                # Use exact word timestamps to keep only words belonging to this clip.
                selected = []
                ordered = cue["words"]
                for wi, word in enumerate(ordered):
                    center = (word["start"] + word["end"]) / 2
                    if seg_start <= center < seg_end:
                        wa, wb = max(word["start"], seg_start), min(word["end"], seg_end)
                        if wb - wa >= 0.02:
                            raw_text = cue.get("raw_text", cue["text"])
                            all_tokens = cue.get("all_tokens", ordered)
                            next_token = next((t for t in all_tokens if t["index"] > word["index"]), None)
                            tail_end = next_token["char_start"] if next_token else len(raw_text)
                            tail = raw_text[word["char_end"]:tail_end]
                            punctuation = re.match(r"\s*([,.;:!?…]+)", tail)
                            display = word["word"] + (punctuation.group(1) if punctuation else "")
                            selected.append((word, wa, wb, display))
                if not selected:
                    continue
                a, b = min(x[1] for x in selected), max(x[2] for x in selected)
                text = " ".join(x[3] for x in selected).strip()
                source.append({"start": a, "end": b, "text": text})
                final.append({"start": offset + a - seg_start, "end": offset + b - seg_start, "text": text})
                for word, wa, wb, _display in selected:
                    source_words.append({"mulai": wa, "selesai": wb, "kata": word["word"]})
                    final_words.append({"mulai": offset + wa - seg_start, "selesai": offset + wb - seg_start, "kata": word["word"]})
            else:
                # Without word-level times, never carry a whole sentence across a
                # clip edge: it may contain words from the discarded take.
                if cue["start"] < seg_start - 1e-6 or cue["end"] > seg_end + 1e-6:
                    continue
                a, b = cue["start"], cue["end"]
                if b - a < 0.03: continue
                source.append({"start": a, "end": b, "text": cue["text"]})
                final.append({"start": offset + a - seg_start, "end": offset + b - seg_start, "text": cue["text"]})
        offset += seg_end - seg_start
    source.sort(key=lambda x: (x["start"], x["end"]))
    final.sort(key=lambda x: (x["start"], x["end"]))
    source_words.sort(key=lambda x: (x["mulai"], x["selesai"]))
    final_words.sort(key=lambda x: (x["mulai"], x["selesai"]))
    return source, final, source_words, final_words


def analyze(srt_path: Path, duration: float, existing_cuts=None):
    srt_path = Path(srt_path)
    cues = parse_srt(srt_path)
    if not cues:
        return {"has_markers": False, "warnings": ["Tidak ada cue SRT terbaca."], "precision": "n/a"}
    tokens, precision, warnings = tokenize(cues, srt_path)
    detected_events, marked = detect(tokens)
    in_range = []
    for event in detected_events:
        if event["start"] < 0 or event["end"] > duration + 0.10:
            warnings.append(f'Frasa "{event["phrase"]}" di luar durasi video ({event["start"]:.3f}–{event["end"]:.3f}s); diabaikan.')
        else:
            in_range.append(event)
    events = sorted(in_range, key=lambda item: item["start"])
    if detected_events and not events:
        raise ValueError("Semua frasa voice marker berada di luar durasi video. Periksa sinkronisasi/timestamp SRT; tidak ada media yang diubah.")
    if not detected_events:
        return {"has_markers": False, "warnings": warnings, "precision": precision, "events": []}
    accepted, state_warnings, history, end_boundary = build_intervals(events, duration)
    warnings.extend(state_warnings)
    if not accepted:
        raise ValueError("Voice marker ditemukan, tetapi tidak ada segmen valid yang lengkap. Periksa urutan skill mulai → skill potong → (opsional) skill selesai; sumber tidak diubah.\n- " + "\n- ".join(warnings))
    # "skill selesai/berhenti" menetapkan batas akhir: buang sisa video setelah batas ini.
    eff_duration = duration if end_boundary is None else min(duration, end_boundary)
    # Intersect voice-selected takes with existing manual scene_plan cuts.
    if existing_cuts:
        import rencana as R
        base_keep = R.simpan({"durasi": eff_duration, "potong": existing_cuts})
        keep = intersections(accepted, base_keep)
    else:
        keep = accepted
    if not keep:
        raise ValueError("Semua segmen voice marker berpotongan dengan rentang potong manual scene_plan; tidak ada video yang tersisa.")
    clean_cues = []
    for cue in cues:
        text = _clean_text(cue["text"], cue["tokens"], marked)
        if text:
            remaining_words = [dict(t) for t in cue["tokens"] if t["index"] not in marked]
            clean_cues.append({"start": cue["start"], "end": cue["end"], "text": text, "raw_text": cue["text"],
                               "words": remaining_words, "all_tokens": cue["tokens"]})
    if precision == "cue-level SRT":
        for cue in clean_cues:
            overlaps = any(min(cue["end"], b) - max(cue["start"], a) > 0.03 for a, b in keep)
            contained = any(cue["start"] >= a - 1e-6 and cue["end"] <= b + 1e-6 for a, b in keep)
            if overlaps and not contained:
                warnings.append(f'Cue {cue["start"]:.3f}–{cue["end"]:.3f}s melintasi batas klip dan dihilangkan karena timestamp per kata tidak tersedia.')
    source_cues, final_cues, source_words, final_words = _retime_cues(clean_cues, keep, precision != "cue-level SRT")
    return {"has_markers": True, "precision": precision, "warnings": warnings, "events": events,
            "marked_indices": sorted(marked), "history": history, "keep": keep,
            "cuts": complement(keep, eff_duration), "end_boundary": end_boundary,
            "source_cues": source_cues, "final_cues": final_cues,
            "source_words": source_words, "final_words": final_words,
            "accepted_before_manual_cuts": accepted}


def apply_to_plan(plan: dict, result: dict) -> dict:
    """Create an ephemeral source-time plan. Never modify scene_plan.json on disk."""
    if not result.get("has_markers"):
        return plan
    out = copy.deepcopy(plan)
    keep = result["keep"]
    out["potong"] = result["cuts"]
    scenes = []
    next_id = 1
    for scene in plan.get("adegan", []):
        for a, b in keep:
            lo, hi = max(scene["mulai"], a), min(scene["selesai"], b)
            if hi - lo >= 0.5:
                item = copy.deepcopy(scene)
                item["id"] = next_id; item["mulai"] = round(lo, 6); item["selesai"] = round(hi, 6)
                # keyframe subjek/bingkai tetap mengikuti timeline asli bila adegan terpotong
                if lo > scene["mulai"] and (scene.get("subjek") or scene.get("bingkai_video")):
                    item["_geser_lokal"] = round(lo - scene["mulai"], 6)
                scenes.append(item); next_id += 1
    if not scenes:
        raise ValueError("Tidak ada adegan scene_plan yang tersisa pada klip voice marker. Buat ulang scene_plan menggunakan rentang KEEP dari VOICE_MARKERS_REPORT.json.")
    out["adegan"] = scenes
    if out.get("thumb"):
        t = float(out["thumb"].get("detik", 0))
        if not any(a <= t < b for a, b in keep):
            out["thumb"]["detik"] = keep[0][0] + min(1.0, (keep[0][1] - keep[0][0]) / 2)
    return out


def write_outputs(result: dict, folder: Path, srt_path: Path):
    folder = Path(folder)
    if not result.get("has_markers"):
        return None, None
    source_path = folder / "sub_voice_clean_source.srt"
    final_path = folder / "sub_final.srt"
    _write_srt(result["source_cues"], source_path)
    _write_srt(result["final_cues"], final_path)
    # Keep genuine word timings for kinetic subtitle rendering and downstream editors.
    if result["precision"] != "cue-level SRT":
        source_path.with_suffix(".words.json").write_text(json.dumps(result["source_words"], ensure_ascii=False, indent=2), encoding="utf-8")
        final_path.with_suffix(".words.json").write_text(json.dumps(result["final_words"], ensure_ascii=False, indent=2), encoding="utf-8")
    report = {
        "versi": 1, "sumber_srt": Path(srt_path).name, "precision": result["precision"],
        "lead_seconds": LEAD_SECONDS, "fps_rounding": "inward_to_30fps",
        "events": result["events"], "history": result["history"],
        "keep": result["keep"], "cut": result["cuts"], "end_boundary": result.get("end_boundary"),
        "warnings": result["warnings"],
        "final_duration": round(sum(b - a for a, b in result["keep"]), 3)
    }
    (folder / "VOICE_MARKERS_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Voice Marker Report", "", f'- Sumber: `{Path(srt_path).name}`', f'- Presisi timestamp: **{result["precision"]}**',
             f'- Jeda aman: **{LEAD_SECONDS:.1f} detik**', f'- Durasi hasil klip: **{report["final_duration"]:.2f} detik**', "",
             "## Klip yang dipertahankan", ""]
    for i, (a, b) in enumerate(result["keep"], 1): lines.append(f"{i}. `{a:.3f}s` – `{b:.3f}s` (**{b-a:.2f}s**) ")
    lines += ["", "## Riwayat perintah", ""]
    for h in result["history"]:
        lines.append("- " + json.dumps(h, ensure_ascii=False))
    if result["warnings"]:
        lines += ["", "## Peringatan", ""] + [f"- {w}" for w in result["warnings"]]
    lines += ["", "`sub_final.srt` berisi subtitle bersih dengan timestamp timeline video hasil gabungan. `sub_voice_clean_source.srt` adalah bahan internal timeline sumber.", ""]
    (folder / "VOICE_MARKERS_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    return source_path, final_path


def analyze_and_apply(folder: Path, srt_path: Path, plan: dict):
    result = analyze(srt_path, float(plan["durasi"]), plan.get("potong", []))
    if not result.get("has_markers"):
        return plan, srt_path, result
    derived = apply_to_plan(plan, result)
    source_path, final_path = write_outputs(result, folder, srt_path)
    print(f'VOICE MARKER: {len(result["events"])} perintah; {len(result["keep"])} klip dipertahankan; '
          f'durasi akhir {sum(b-a for a,b in result["keep"]):.2f}s.')
    print(f"Subtitle bersih: {final_path.name}; laporan: VOICE_MARKERS_REPORT.md")
    for warning in result["warnings"]: print("PERINGATAN VOICE MARKER:", warning)
    return derived, source_path, result
