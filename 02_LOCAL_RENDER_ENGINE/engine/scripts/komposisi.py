"""Kompositor 5.6 (eksekutor deterministik): keyframe subjek, efek tepi, bingkai video,
penilaian mask, dan peta okupansi untuk anti-tabrakan. Tidak ada keputusan konten di sini."""
from __future__ import annotations
import math
import cv2
import numpy as np
import rencana as R

W, H = R.W, R.H
ACUAN = (0.5, 0.62)                  # titik rekaman yang dipindahkan oleh subjek.pos (x, y)
GW, GH, SEL = 54, 96, 20             # peta okupansi 20 px per sel


def mulus(p):
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def antar(frames, t, bawaan):
    """Interpolasi keyframe [{t, ...}] dengan ease mulus; di luar rentang = keyframe ujung."""
    penuh, lalu = [], dict(bawaan)
    for f in sorted(frames, key=lambda z: z.get("t", 0)):
        lalu = {**lalu, **f}
        penuh.append(lalu)
    if not penuh:
        return dict(bawaan)
    if t <= penuh[0].get("t", 0):
        return dict(penuh[0])
    for a, b in zip(penuh, penuh[1:]):
        if t <= b["t"]:
            p = mulus((t - a.get("t", 0)) / max(1e-6, b["t"] - a.get("t", 0)))
            return {k: a[k] + (b[k] - a[k]) * p if k in bawaan else b[k] for k in b}
    return dict(penuh[-1])


def warna_bgr(nilai, tema):
    teks = str(nilai or "var(--aksen)")
    if teks.startswith("var(--"):
        teks = str(tema.get(teks[6:-1], tema["aksen"]))
    h = teks.lstrip("#")
    try:
        return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))
    except (ValueError, IndexError):
        return (210, 160, 120)


# ---------------------------------------------------------------- transform subjek
def pos_bawaan(s, dur):
    """Keyframe preset bila `gerak` diberikan tanpa `pos` (fallback terdokumentasi)."""
    sub = s.get("subjek") or {}
    x = {"kiri": 0.36, "kanan": 0.64}.get(s.get("subjek_pos"), 0.5)
    y = ACUAN[1]
    k = lambda t, x=x, y=y, skala=1.0: {"t": t, "x": x, "y": y, "skala": skala, "rotasi": 0}
    gerak = sub.get("gerak")
    if gerak == "masuk":
        return [k(0, x=x - 0.85), k(min(0.6, dur / 2))]
    if gerak == "keluar":
        return [k(max(0.0, dur - 0.5)), k(dur, x=x + 0.9)]
    if gerak == "geser":
        return [k(0, x=x - 0.06), k(dur, x=x + 0.06)]
    if gerak == "zoom-in":
        return [k(0), k(dur, skala=1.12)]
    if gerak == "zoom-out":
        return [k(0, skala=1.12), k(dur)]
    if gerak == "pop-up":
        return [k(0, y=1 - 0.38 * 0.9, skala=0.9), k(min(0.3, dur / 3), skala=1.06), k(min(0.55, dur / 2))]
    return [k(0, x=x)]


def transform_subjek(s, lok, dur):
    """(x, y, skala, rotasi) atau None bila adegan tidak menggerakkan subjek."""
    sub = s.get("subjek") or {}
    fx = {f["id"]: f.get("params", {}) for f in s.get("fx", [])}
    if not sub.get("aktif") and not ({"FX_SUBJECT_SLIDE", "FX_SUBJECT_ZOOM_POP"} & set(fx)):
        return None
    frames = (sub.get("pos") or pos_bawaan(s, dur)) if sub.get("aktif") else []
    v = antar(frames, lok, {"x": ACUAN[0], "y": ACUAN[1], "skala": 1.0, "rotasi": 0.0})
    x, y, skala, rot = v["x"], v["y"], v["skala"], v["rotasi"]
    if "FX_SUBJECT_SLIDE" in fx:
        p = fx["FX_SUBJECT_SLIDE"]
        lama = max(0.15, min(2.0, float(p.get("durasi", 0.55))))
        arah = 1 if p.get("dari") == "kanan" else -1
        x += arah * float(p.get("jarak", 0.35)) * (1 - mulus(lok / lama))
    if "FX_SUBJECT_ZOOM_POP" in fx:
        p = fx["FX_SUBJECT_ZOOM_POP"]
        lama = max(0.15, min(1.5, float(p.get("duration", 0.45))))
        if lok < lama:
            skala *= 1 + max(0.0, min(0.2, float(p.get("amount", 0.08)))) * math.sin(math.pi * lok / lama)
    return (x, y, skala, rot)


def matriks(tr, w=W, h=H):
    """Matriks affine 2x3 untuk kanvas w x h."""
    x, y, skala, rot = tr
    ax, ay = ACUAN[0] * w, ACUAN[1] * h
    M = cv2.getRotationMatrix2D((ax, ay), -rot, skala)
    M[0, 2] += x * w - ax
    M[1, 2] += y * h - ay
    return M.astype(np.float32)


def ubah(img, tr, alpha=False):
    if tr is None:
        return img
    return cv2.warpAffine(img, matriks(tr, img.shape[1], img.shape[0]), (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_CONSTANT if alpha else cv2.BORDER_REPLICATE, borderValue=0)


# ---------------------------------------------------------------- efek tepi & bayang
def _campur(out, mask, warna, kuat=1.0):
    """Lukis `warna` di atas out memakai mask uint8 (hanya di kotak yang terisi)."""
    x, y, w, h = cv2.boundingRect(mask)
    if not w:
        return
    roi = out[y:y + h, x:x + w]
    a = (mask[y:y + h, x:x + w].astype(np.float32) * (kuat / 255.0))[:, :, None]
    roi[:] = np.clip(roi * (1 - a) + np.array(warna, np.float32) * a, 0, 255).astype(np.uint8)


def tepi_dari_adegan(s):
    for f in s.get("fx", []):
        if f["id"] == "FX_SUBJECT_GLOW_RIM":
            p = f.get("params", {})
            return {"jenis": "rim", "warna": p.get("warna", "var(--aksen)"), "tebal": int(p.get("tebal", 8)), "glow": int(p.get("glow", 28))}
    return (s.get("subjek") or {}).get("tepi")


def _glow(a, tebal, glow):
    """Cincin cahaya di luar siluet: dilate, blur, dikurangi alpha (dihitung 1/4 resolusi)."""
    kecil = cv2.resize(a, (a.shape[1] // 4, a.shape[0] // 4), interpolation=cv2.INTER_AREA)
    k = max(1, tebal // 4) * 2 + 1
    halo = cv2.GaussianBlur(cv2.dilate(kecil, np.ones((k, k), np.uint8)), (0, 0), max(1.0, glow / 8))
    halo = cv2.resize(halo, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.subtract(halo, a)


def tepi_belakang(out, a, cfg, tema, bayang=False):
    if bayang:
        kecil = cv2.resize(a, (a.shape[1] // 4, a.shape[0] // 4), interpolation=cv2.INTER_AREA)
        kecil = cv2.warpAffine(cv2.GaussianBlur(kecil, (0, 0), 6), np.float32([[1, 0, 5], [0, 1, 6]]), (kecil.shape[1], kecil.shape[0]))
        _campur(out, cv2.resize(kecil, (a.shape[1], a.shape[0])), (0, 0, 0), 0.42)
    if not cfg or cfg.get("jenis") == "none":
        return
    warna, tebal, glow = warna_bgr(cfg.get("warna"), tema), int(cfg.get("tebal", 6)), int(cfg.get("glow", 24))
    if cfg["jenis"] == "outline" and tebal > 0:
        luas = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * tebal + 1, 2 * tebal + 1)))
        _campur(out, cv2.subtract(luas, a), warna)
    if cfg["jenis"] in ("glow", "outline") and glow > 0:
        _campur(out, _glow(a, tebal, glow), warna, 0.85)


def tepi_depan(out, a, cfg, tema):
    """Rim: cahaya tipis di tepi dalam subjek, digambar setelah subjek."""
    if not cfg or cfg.get("jenis") != "rim":
        return
    warna, tebal, glow = warna_bgr(cfg.get("warna"), tema), max(2, int(cfg.get("tebal", 6))), int(cfg.get("glow", 24))
    dalam = cv2.subtract(a, cv2.erode(a, np.ones((tebal, tebal), np.uint8)))
    _campur(out, cv2.GaussianBlur(dalam, (0, 0), tebal / 2), warna, 0.9)
    if glow > 0:
        _campur(out, _glow(a, tebal, glow), warna, 0.55)


def tempel_subjek(out, subjek, a):
    m = cv2.merge([a] * 3)
    return cv2.add(cv2.multiply(subjek, m, scale=1 / 255), cv2.multiply(out, 255 - m, scale=1 / 255))


# ---------------------------------------------------------------- mutu mask
class PemeriksaMask:
    """Mask buruk 3 kali berturut-turut -> adegan itu kembali ke latar asli (tidak bolak-balik)."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.lalu = None; self.buruk = 0; self.gagal = False; self.alasan = ""

    def periksa(self, alpha):
        """Kembalikan alpha yang boleh dipakai, atau None."""
        if self.gagal:
            return None
        kecil = cv2.resize(alpha, (GW * 4, GH * 4), interpolation=cv2.INTER_AREA)
        isi = kecil > 127
        luas = float(isi.mean())
        ragu = float(((kecil > 40) & (kecil < 215)).sum()) / max(1, int((kecil > 40).sum()))
        alasan = ""
        if not 0.03 <= luas <= 0.90:
            alasan = f"luas subjek {luas:.0%}"
        elif ragu > 0.35:
            alasan = f"tepi tidak tegas {ragu:.0%}"
        elif self.lalu is not None:
            iou = float((isi & (self.lalu[1] > 127)).sum()) / max(1, int((isi | (self.lalu[1] > 127)).sum()))
            if iou < 0.5:
                alasan = f"mask melompat (IoU {iou:.2f})"
        if not alasan:
            self.buruk = 0; self.lalu = (alpha, kecil)
            return alpha
        self.buruk += 1; self.alasan = alasan
        if self.buruk >= 3 or self.lalu is None:
            self.gagal = True
            return None
        return self.lalu[0]


# ---------------------------------------------------------------- bingkai video
def keadaan_bingkai(s, lok, dur):
    """Posisi bingkai (px) pada waktu lokal; keyframe rect + preset gerak + FX_FRAME_FLOAT."""
    bv = s.get("bingkai_video") or {}
    gaya = bv.get("gaya") or {}
    v = antar(bv.get("rect") or [dict(R.BINGKAI_BAWAAN)], lok,
              {"x": R.BINGKAI_BAWAAN["x"], "y": R.BINGKAI_BAWAAN["y"], "w": R.BINGKAI_BAWAAN["w"], "h": R.BINGKAI_BAWAAN["h"],
               "r": gaya.get("radius", 28), "rot": 0.0})
    x, y, w, h = v["x"] * W, v["y"] * H, v["w"] * W, v["h"] * H
    rot, zoom, gerak = v["rot"], 1.0, bv.get("gerak", "static")
    if gerak == "float":
        y += 8 * math.sin(lok * 2 * math.pi * 0.35)
    elif gerak == "tilt":
        rot += 2.0 * math.sin(lok * 2 * math.pi * 0.22)
    elif gerak == "zoom":
        zoom = 1 + 0.08 * min(1.0, lok / max(0.1, dur))
    elif gerak == "slide-in":
        x -= (x + w + 60) * (1 - mulus(lok / min(0.6, dur / 2)))
    elif gerak == "slide-out":
        x += (W - x + 60) * mulus((lok - (dur - 0.5)) / 0.5)
    for f in s.get("fx", []):
        if f["id"] == "FX_FRAME_FLOAT":
            p = f.get("params", {})
            y += max(0.0, min(30.0, float(p.get("amount", 10)))) * math.sin(lok * 2 * math.pi * max(0.05, min(2.0, float(p.get("rate", 0.3)))))
    return {"x": x, "y": y, "w": w, "h": h, "r": float(v["r"]), "rot": rot, "zoom": zoom}


def mask_bulat(w, h, r):
    m = np.zeros((h, w), np.uint8)
    r = int(max(0, min(r, w / 2 - 1, h / 2 - 1)))
    if r == 0:
        m[:] = 255
        return m
    cv2.rectangle(m, (r, 0), (w - 1 - r, h - 1), 255, -1)
    cv2.rectangle(m, (0, r), (w - 1, h - 1 - r), 255, -1)
    for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)):
        cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m


def _potong(img, w, h, fokus_y, zoom, isi):
    ih, iw = img.shape[:2]
    if isi == "contain":
        latar = cv2.GaussianBlur(cv2.resize(_potong(img, max(2, w // 8), max(2, h // 8), fokus_y, 1.0, "cover"), (w, h)), (0, 0), 12) // 2
        k = min(w / iw, h / ih) * zoom
        kecil = cv2.resize(img, (max(1, int(iw * k)), max(1, int(ih * k))), interpolation=cv2.INTER_AREA)
        kh, kw = min(h, kecil.shape[0]), min(w, kecil.shape[1])
        oy, ox = (kecil.shape[0] - kh) // 2, (kecil.shape[1] - kw) // 2
        latar[(h - kh) // 2:(h - kh) // 2 + kh, (w - kw) // 2:(w - kw) // 2 + kw] = kecil[oy:oy + kh, ox:ox + kw]
        return latar
    cw, ch = (iw, iw * h / w) if w / h > iw / ih else (ih * w / h, ih)
    cw, ch = cw / zoom, ch / zoom
    x0 = (iw - cw) / 2
    y0 = min(ih - ch, max(0.0, fokus_y * ih - ch * 0.45))
    bagian = img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    return cv2.resize(bagian, (w, h), interpolation=cv2.INTER_AREA if bagian.shape[0] > h else cv2.INTER_LINEAR)


def gambar_bingkai(out, frame, st_b, s, tema, alpha=None):
    """Video (atau cutout) di dalam bingkai bersudut bulat: bayang, glow, isi, border, rotasi."""
    bv = s.get("bingkai_video") or {}
    gaya = bv.get("gaya") or {}
    w, h = max(8, int(round(st_b["w"]))), max(8, int(round(st_b["h"])))
    fokus, isi = float(s.get("fokus_y", 0.40)), bv.get("isi_gambar", "cover")
    konten = _potong(frame, w, h, fokus, st_b["zoom"], isi)
    if gaya.get("grade") == "kino":
        f = np.clip((konten.astype(np.float32) - 127.5) * 1.1 + 124, 0, 255)
        gelap = 1 - f.mean(axis=2, keepdims=True) / 255
        konten = np.clip(f + np.array([14, 2, -8], np.float32) * gelap + np.array([-8, 0, 12], np.float32) * (1 - gelap), 0, 255).astype(np.uint8)
    radius = st_b["r"]
    # kanvas lokal dengan ruang untuk bayang/glow, lalu diputar dan ditempel
    pad = 120
    lw, lh = w + 2 * pad, h + 2 * pad
    bentuk = np.zeros((lh, lw), np.uint8)
    bentuk[pad:pad + h, pad:pad + w] = mask_bulat(w, h, radius)
    dalam = np.zeros((lh, lw, 3), np.uint8)
    cx, cy = st_b["x"] + w / 2, st_b["y"] + h / 2
    M = cv2.getRotationMatrix2D((lw / 2, lh / 2), -st_b["rot"], 1.0)
    M[0, 2] += cx - lw / 2
    M[1, 2] += cy - lh / 2
    bentuk_k = cv2.warpAffine(bentuk, M, (W, H), flags=cv2.INTER_LINEAR)
    if gaya.get("bayang", True):
        kecil = cv2.GaussianBlur(cv2.resize(bentuk_k, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 7)
        kecil = cv2.warpAffine(kecil, np.float32([[1, 0, 0], [0, 1, 7]]), (W // 4, H // 4))
        _campur(out, cv2.subtract(cv2.resize(kecil, (W, H)), bentuk_k), (0, 0, 0), 0.6)
    border = gaya.get("border") or {}
    warna = warna_bgr(border.get("warna"), tema)
    if gaya.get("glow", 0) > 0:
        _campur(out, _glow(bentuk_k, 4, int(gaya["glow"])), warna, 0.9)
    if bv.get("sumber") == "cutout" and alpha is not None:
        # panel redup dari latar di belakang, lalu subjek tanpa latar di dalam bingkai
        x0, y0 = max(0, int(st_b["x"])), max(0, int(st_b["y"]))
        panel = cv2.resize(out[y0:y0 + h, x0:x0 + w], (w, h)) if out[y0:y0 + h, x0:x0 + w].size else np.zeros((h, w, 3), np.uint8)
        a = _potong(alpha, w, h, fokus, st_b["zoom"], isi)
        konten = tempel_subjek((panel * 0.65).astype(np.uint8), konten, a)
    dalam[pad:pad + h, pad:pad + w] = konten
    konten_k = cv2.warpAffine(dalam, M, (W, H), flags=cv2.INTER_LINEAR)
    x, y, bw, bh = cv2.boundingRect(bentuk_k)
    if not bw:
        return
    m = cv2.merge([bentuk_k[y:y + bh, x:x + bw]] * 3)
    roi = out[y:y + bh, x:x + bw]
    roi[:] = cv2.add(cv2.multiply(konten_k[y:y + bh, x:x + bw], m, scale=1 / 255), cv2.multiply(roi, 255 - m, scale=1 / 255))
    tebal = int(border.get("tebal", 3 if "border" in gaya else 0))
    if tebal > 0:
        cincin = np.zeros((lh, lw), np.uint8)
        luar = mask_bulat(w, h, radius)
        isi_m = np.zeros_like(luar)
        if w > 2 * tebal and h > 2 * tebal:
            isi_m[tebal:h - tebal, tebal:w - tebal] = mask_bulat(w - 2 * tebal, h - 2 * tebal, max(0, radius - tebal))
        cincin[pad:pad + h, pad:pad + w] = cv2.subtract(luar, isi_m)
        _campur(out, cv2.warpAffine(cincin, M, (W, H), flags=cv2.INTER_LINEAR), warna)


# ---------------------------------------------------------------- okupansi anti-tabrakan
def mask_perkiraan(subjek_pos):
    """Tanpa matte: siluet perkiraan talking-head (kepala + badan) sesuai subjek_pos."""
    m = np.zeros((GH * 4, GW * 4), np.uint8)
    cx = int({"kiri": 0.34, "kanan": 0.66}.get(subjek_pos, 0.5) * m.shape[1])
    cv2.ellipse(m, (cx, int(.38 * m.shape[0])), (int(.19 * m.shape[1]), int(.14 * m.shape[0])), 0, 0, 360, 255, -1)
    cv2.rectangle(m, (cx - int(.34 * m.shape[1]), int(.53 * m.shape[0])), (cx + int(.34 * m.shape[1]), m.shape[0]), 255, -1)
    return m


def peta(mask, transforms, clearance):
    """Grid GH x GW (bool) gabungan seluruh transform, dilebarkan `clearance` px."""
    kecil = cv2.resize(mask, (GW * 4, GH * 4), interpolation=cv2.INTER_AREA)
    gabung = np.zeros_like(kecil)
    for tr in transforms or [None]:
        gabung = np.maximum(gabung, ubah(kecil, tr, alpha=True))
    g = (cv2.resize(gabung, (GW, GH), interpolation=cv2.INTER_AREA) > 40).astype(np.uint8)
    n = int(math.ceil(clearance / SEL))
    if n:
        g = cv2.dilate(g, np.ones((2 * n + 1, 2 * n + 1), np.uint8))
    return g


def grid_kotak(kotak, clearance):
    """Grid dari kotak px [{x,y,w,h}] (mis. posisi bingkai video), dilebarkan `clearance`."""
    g = np.zeros((GH, GW), np.uint8)
    for b in kotak:
        x0, y0 = max(0, int((b["x"] - clearance) // SEL)), max(0, int((b["y"] - clearance) // SEL))
        x1, y1 = min(GW, int(math.ceil((b["x"] + b["w"] + clearance) / SEL))), min(GH, int(math.ceil((b["y"] + b["h"] + clearance) / SEL)))
        if x1 > x0 and y1 > y0:
            g[y0:y1, x0:x1] = 1
    return g


def teks_grid(g):
    return "".join("1" if v else "0" for v in g.ravel())


def kotak_grid(g):
    ys, xs = np.nonzero(g)
    if not len(xs):
        return None
    return [int(xs.min()) * SEL, int(ys.min()) * SEL, int(xs.max() + 1) * SEL, int(ys.max() + 1) * SEL]
