#!/usr/bin/env python3
"""Gerbang mekanis naskah. Pakai: python cek_naskah.py naskah.md
Berkas berisi judul bagian: ## Judul, ## Pesan inti, ## Naskah, ## Verifikasi, ## Catatan produksi.
Lolos gerbang ini hanya syarat perlu; penilaian editorial tetap mengikuti references/narasi.md."""
import re, sys
from pathlib import Path
import konfig

ISYARAT = r"\[(jeda|tekankan|pelan|JEDA_EKSPRESI|JEDA_TRANSISI)\]"
KLAIM = r"\d|\b(penelitian|riset|studi|ilmuwan|dokter|data|statistik|terbukti|menurut|hadis|hadits|rasulullah|nabi|al-?qur'?an|ayat|qs|hr|undang-undang|sejarah)\b"
ARAHAN = r"\b(kamera|zoom|b-?roll|overlay|subtitle|sfx|musik latar|close ?up|adegan)\b|\[MOTION\]|\[SFX"


def bagian(teks):
    p = re.split(r"(?m)^##\s+(.+?)\s*$", teks)
    return {p[i].strip().lower(): p[i + 1].strip() for i in range(1, len(p) - 1, 2)}


def periksa(teks, prof):
    b, galat, awas = bagian(teks), [], []
    for wajib in ("judul", "pesan inti", "naskah"):
        if not b.get(wajib):
            galat.append(f"bagian '## {wajib}' kosong atau hilang")
    n = b.get("naskah", "")
    if re.search(r"\[(ISI|TODO)|\bXXX\b", n):
        galat.append("masih ada isian [ISI ...] yang belum dilengkapi")
    if m := re.search(ARAHAN, n, re.I):
        galat.append(f"arahan produksi tercampur di naskah: '{m.group(0)}'")
    bersih = re.sub(ISYARAT, " ", n)
    if m := re.search(r"\[[^\]]*\]", bersih):
        if not re.match(r"\[(ISI|TODO|MOTION|SFX)", m.group(0)):
            galat.append(f"isyarat tidak dikenal: {m.group(0)}")
    kalimat = [k.strip() for k in re.split(r"(?<=[.!?])\s+|\n+", bersih) if k.strip()]
    kata = len(re.findall(r"\w+(?:[-']\w+)*", bersih))
    detik = kata / prof["kata_per_menit"] * 60 + .8 * len(re.findall(ISYARAT, n))
    lo, hi = prof["durasi_target"]
    if kata and not lo * .9 <= detik <= hi * 1.1:
        galat.append(f"perkiraan durasi {detik:.0f} dtk di luar target {lo}-{hi} dtk")
    awas += [f"kalimat panjang ({len(k.split())} kata): {k[:50]}..." for k in kalimat if len(k.split()) > 22]
    norm = [re.sub(r"\W+", " ", k).lower().strip() for k in kalimat]
    galat += [f"kalimat berulang: '{k}'" for k in sorted({k for k in norm if len(k.split()) > 3 and norm.count(k) > 1})]
    if kalimat and re.match(r"(?i)(tahukah (kamu|anda)|di era (sekarang|modern)|halo (guys|semuanya))", kalimat[0]):
        galat.append("pembuka klise")
    ver = b.get("verifikasi", "")
    terverifikasi = [re.sub(r"\W+", " ", x).lower() for x in re.findall(r"(?mi)^-\s*TERVERIFIKASI:\s*\"(.+?)\"\s*\|\s*sumber:\s*\S+", ver)]
    ditandai = [re.sub(r"\W+", " ", x).lower() for x in re.findall(r"(?mi)^-\s*PERLU CEK:\s*\"(.+?)\"", ver)]
    belum = []
    for k in kalimat:
        if not re.search(KLAIM, k, re.I):
            continue
        kk = re.sub(r"\W+", " ", k).lower()
        if any(x.strip() in kk for x in terverifikasi):
            continue
        if any(x.strip() in kk for x in ditandai):
            belum.append(k)
        else:
            galat.append(f"klaim belum dicatat di '## Verifikasi': {k[:70]}")
    status = "BELUM SIAP" if galat else "MENUNGGU VERIFIKASI" if belum else "SIAP REKAM"
    return dict(status=status, kata=kata, detik=round(detik), galat=galat, peringatan=awas, perlu_cek=belum)


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_file():
        sys.exit(__doc__)
    prof = konfig.muat()
    h = periksa(Path(sys.argv[1]).read_text(encoding="utf-8-sig"), prof)
    print(f"STATUS: {h['status']}\n{h['kata']} kata, perkiraan {h['detik']} dtk pada {prof['kata_per_menit']} kata/menit (+0,8 dtk per isyarat)")
    for label, k in (("GALAT", "galat"), ("PERINGATAN", "peringatan"), ("PERLU CEK", "perlu_cek")):
        for x in h[k]:
            print(f"- {label}: {x}")
    sys.exit(0 if h["status"] == "SIAP REKAM" else 1)
