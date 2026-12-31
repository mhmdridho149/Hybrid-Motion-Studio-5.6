#!/usr/bin/env python3
"""SRT -> ASS kinetik. Waktu digeser sesuai scene_plan.potong; disembunyikan saat kinetic_typo."""
import json, re, sys
from pathlib import Path
import konfig, rencana as R


WAKTU = re.compile(r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})")


def baca_srt(teks, lewat=None):
    cue = []
    for blok in re.split(r"\n\s*\n", teks.replace("\r", "").strip()):
        baris = blok.split("\n")
        for i, b in enumerate(baris):
            m = WAKTU.search(b)
            if m:
                g = m.groups()
                a, z = (int(g[k]) * 3600 + int(g[k + 1]) * 60 + int(g[k + 2]) + int(g[k + 3].ljust(3, "0")) / 1000 for k in (0, 4))
                isi = re.sub(r"<[^>]+>|\{[^}]*\}", "", " ".join(baris[i + 1:])).replace("\\", "").strip()
                if isi and z > a:
                    cue.append((a, z, isi))
                elif lewat is not None:
                    lewat.append(f"cue kosong atau waktu terbalik: {m.group(0)}")
                break
        else:
            if lewat is not None:
                lewat.append(f"blok tanpa baris waktu: {blok[:40]!r}")
    return cue


def pecah(kata):
    """Kelompok 3-4 kata (cue pendek dibiarkan utuh)."""
    n = len(kata)
    k = max(1, -(-n // 4))
    dasar, sisa = divmod(n, k)
    i = 0
    for j in range(k):
        u = dasar + (j < sisa)
        yield kata[i:i + u]
        i += u


def lebar_kata(w, fs):
    """Perkiraan lebar (sengaja berlebih) untuk Arial Black."""
    return fs * sum(1.0 if c in "MWmw" else .8 if c.isupper() else .7 if c.isdigit() else .66 for c in w)


def cap(t):
    cs = round(t * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def bersih(w):
    return re.sub(r"[^\w-]", "", w).lower()


def warna(hexa):
    h = hexa.lstrip("#")
    return f"&H{h[4:6]}{h[2:4]}{h[0:2]}&".upper()


def buat(cue, plan, prof, kata_waktu=None):
    """kata_waktu: [{mulai, selesai, kata}] dari alat transkripsi; hanya ini yang boleh disorot per kata."""
    st = prof["subtitle"]
    fs0, preset = st["ukuran"], st["preset"]
    besar0 = int(fs0 * 1.2)
    aksen = warna(R.tema(plan)["aksen"])
    potong = R.bulatkan(plan.get("potong", []))
    kunci = {bersih(w) for k in plan.get("kata_kunci", []) for w in k.split()}
    diam = [(R.geser(s["mulai"], potong), R.geser(s["selesai"], potong)) for s in plan["adegan"]
            if not s.get("subtitle", s["komposisi"] != "kinetic_typo")]
    # split screen 5.6: subtitle di puncak panel pembicara agar tidak menutupi wajah
    atas = [(R.geser(s["mulai"], potong), R.geser(s["selesai"], potong)) for s in plan["adegan"]
            if R.adalah_56(plan) and not R.bingkai_aktif(s)
            and (s.get("mode_visual") or ("C" if s["komposisi"] == "split_screen" else "")) == "C"]
    ml, mr, mv = R.SAFE[0], R.W - R.SAFE[2], R.H - R.SAFE[3] + 20
    border, tebal, bayang = {"kotak": (3, 12, 0), "bersih": (1, 3, 1)}.get(preset, (1, 7, 2))
    out = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {R.W}", f"PlayResY: {R.H}", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
           f"Style: Utama,{st['font']},{fs0},&H00F2FAFF,&H00F2FAFF,&H00180E14,&H90000000,0,0,0,0,100,100,0,0,{border},{tebal},{bayang},2,{ml},{mr},{mv},1", "",
           "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for a, z, isi in cue:
        a, z = R.geser(a, potong), R.geser(z, potong)
        if z - a < 0.1:
            continue
        kelompok = list(pecah(isi.split()))
        total = sum(len(" ".join(k)) for k in kelompok)
        per_cue = [w for w in (kata_waktu or []) if a <= R.geser((w["mulai"] + w["selesai"]) / 2, potong) < z]
        if len(per_cue) != len(isi.split()):
            per_cue = []
        t, dipakai = a, 0
        for k in kelompok:
            u = t + (z - a) * len(" ".join(k)) / total
            asli = per_cue[dipakai:dipakai + len(k)]
            dipakai += len(k)
            if asli:
                t, u = max(a, R.geser(asli[0]["mulai"], potong)), min(z, R.geser(asli[-1]["selesai"], potong))
            if not any(x <= (t + u) / 2 < y for x, y in diam):
                letak = r"{\an8\pos(486,800)}" if any(x <= (t + u) / 2 < y for x, y in atas) else ""
                sorot = [bersih(w) in kunci or bool(re.search(r"\d", w)) for w in k]
                skala = min([1.0] + [820 / lebar_kata(w, besar0 if s else fs0) for w, s in zip(k, sorot)])
                fs, fsk = int(fs0 * skala), int(besar0 * skala)
                if asli:
                    for i, w in enumerate(asli):
                        m0 = t if i == 0 else R.geser(w["mulai"], potong)
                        m1 = u if i == len(asli) - 1 else R.geser(asli[i + 1]["mulai"], potong)
                        baris = " ".join((rf"{{\c{aksen}\fscx96\fscy96\t(0,120,\fscx104\fscy104)}}{x}{{\c&HF2FAFF&\fscx100\fscy100}}") if j == i else x for j, x in enumerate(k))
                        out.append(f"Dialogue: 0,{cap(m0)},{cap(m1)},Utama,,0,0,0,,{letak}{{\\fs{fs}}}{baris}")
                else:
                    efek = r"{\fad(120,80)}" if preset == "bersih" else r"{\fscx82\fscy82\t(0,120,\fscx100\fscy100)}"
                    teks = " ".join(rf"{{\c{aksen}\fs{fsk}}}{w}{{\c&HF2FAFF&\fs{fs}}}" if s else w for w, s in zip(k, sorot))
                    out.append(f"Dialogue: 0,{cap(t)},{cap(u)},Utama,,0,0,0,,{letak}{efek}{{\\fs{fs}}}{teks}")
            t = u
    return "\n".join(out) + "\n"


def dari_berkas(srt, plan, prof, keluar):
    lewat = []
    cue = baca_srt(Path(srt).read_text(encoding="utf-8-sig", errors="replace"), lewat)
    for x in lewat:
        print("PERINGATAN:", x)
    if not cue:
        raise SystemExit(f"Tidak ada cue terbaca di {srt}")
    for a, z, isi in cue:
        if len(isi) / (z - a) > 22:
            print(f"PERINGATAN: subtitle sulit terbaca pada detik {a:.1f}")
        if z > plan["durasi"] + .5:
            print(f"PERINGATAN: cue detik {a:.1f} melewati durasi video")
    wj = Path(srt).with_suffix(".words.json")
    kata = None
    if wj.is_file():
        # Accept the HMS canonical format and common Groq word/segment JSON layouts.
        from voice_marker import _extract_words_json
        parsed = _extract_words_json(wj)
        if parsed:
            kata = [{"mulai": w["start"], "selesai": w["end"], "kata": w["word"]} for w in parsed]
        else:
            print(f"PERINGATAN: sidecar kata {wj.name} tidak terbaca; subtitle memakai pembagian cue biasa.")
    hasil = buat(cue, plan, prof, kata)
    Path(keluar).write_text(hasil, encoding="utf-8-sig")
    return hasil.count("Dialogue:")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("Pakai: python srt_to_ass.py video.srt scene_plan.json keluar.ass")
    plan = R.muat_valid(sys.argv[2])
    print(dari_berkas(sys.argv[1], plan, konfig.muat(), sys.argv[3]), "baris")
