"""Far-background procedural generator; one cached static texture per export."""
from __future__ import annotations
import numpy as np
import cv2

W,H=1080,1920
_PRESETS={
 "dark-textured":((11,13,26),(52,30,69)),
 "mesh-glow":((9,18,34),(25,61,79)),
 "digital-grid":((5,15,28),(16,44,68)),
 "warm-reflective":((23,16,22),(81,48,42)),
 "night-bokeh":((8,11,25),(37,35,67)),
 "rain-mist":((19,28,39),(48,67,76)),
 "uplifting":((23,23,40),(84,54,55)),
}
_CACHE={}
def latar(preset="dark-textured",accent=(80,145,210),seed=7,variant=None):
    key=(preset,tuple(accent),int(seed),variant)
    if key in _CACHE: return _CACHE[key].copy()
    top,bot=_PRESETS.get(preset,_PRESETS["dark-textured"])
    # Low-res gradient keeps CPU and memory cost small.
    y=np.linspace(0,1,480,dtype=np.float32)[:,None,None]
    a=np.array(top,dtype=np.float32)[None,None,:]; b=np.array(bot,dtype=np.float32)[None,None,:]
    small=np.broadcast_to(a*(1-y)+b*y,(480,270,3)).copy().astype(np.uint8)
    img=cv2.resize(small,(W,H),interpolation=cv2.INTER_CUBIC)
    # Soft accent glow from a blurred ellipse.
    glow=np.zeros_like(img); cv2.ellipse(glow,(800,480),(500,680),-18,0,360,tuple(int(x) for x in accent),-1)
    glow=cv2.GaussianBlur(glow,(0,0),150); img=cv2.addWeighted(img,1.0,glow,.15,0)
    if preset in ("digital-grid","mesh-glow"):
        overlay=img.copy()
        step=100 if preset=="digital-grid" else 160
        for x in range(0,W,step): cv2.line(overlay,(x,0),(x,H),(accent[0],accent[1],accent[2]),1,cv2.LINE_AA)
        for yy in range(0,H,step): cv2.line(overlay,(0,yy),(W,yy),(accent[0],accent[1],accent[2]),1,cv2.LINE_AA)
        img=cv2.addWeighted(img,.92,overlay,.08,0)
    # Fine texture, deterministic and very subtle.
    rng=np.random.default_rng(int(seed)); noise=rng.normal(0,1.15,(H,W,1)).astype(np.float32)
    img=np.clip(img.astype(np.float32)+noise,0,255).astype(np.uint8)
    _CACHE[key]=img
    return img.copy()


# ---------------------------------------------------------------- latar gerak (5.6)
GERAK = ("parallax-grid", "mesh-glow", "aurora-flow", "liquid-mesh")
_LW, _LH = 270, 480


def gerak(dasar, jenis, t, aksen=(80,145,210), aksen2=(115,93,255), seed=7):
    """Lapisan latar bergerak di atas latar statis. Maks 3 lapis, dihitung 1/4 resolusi,
    deterministik terhadap (t, seed). Warna dalam urutan BGR."""
    if not jenis:
        return dasar
    kecil = np.zeros((_LH, _LW, 3), np.float32)
    yy, xx = np.mgrid[0:_LH, 0:_LW].astype(np.float32)
    f = (seed % 97) * 0.13
    c1, c2 = np.array(aksen, np.float32), np.array(aksen2, np.float32)
    for nama in list(jenis)[:3]:
        if nama == "parallax-grid":
            for jarak, laju, kuat in ((48, 16.0, .10), (26, 7.0, .05)):
                geser = (t * laju) % jarak
                garis = (((yy - geser) % jarak) < 1.2) | (((xx + geser * .4) % jarak) < 1.2)
                kecil += garis[:, :, None] * c1 * kuat
        elif nama == "mesh-glow":
            for i, warna in enumerate((c1, c2, c1)):
                cx = _LW * (.5 + .34 * np.sin(t * (.31 + i * .11) + f + i * 2.1))
                cy = _LH * (.45 + .30 * np.cos(t * (.23 + i * .09) + f + i * 1.7))
                kecil += np.exp(-(((xx - cx) / 70) ** 2 + ((yy - cy) / 100) ** 2))[:, :, None] * warna * .30
        elif nama == "aurora-flow":
            for i, warna in enumerate((c1, c2)):
                pusat = _LH * (.28 + .26 * i) + 34 * np.sin(xx / 52 + t * (.7 + .25 * i) + f) + 18 * np.sin(xx / 23 - t * .5)
                kecil += np.exp(-((yy - pusat) / 36) ** 2)[:, :, None] * warna * .28
        elif nama == "liquid-mesh":
            v = (np.sin(xx / 34 + t * .55 + f) + np.sin(yy / 47 - t * .4) + np.sin((xx + yy) / 61 + t * .33)) / 3
            isi = np.clip((v - .12) * 3.2, 0, 1)
            kecil += isi[:, :, None] * c2 * .22 + np.clip(1 - np.abs(v - .12) * 14, 0, 1)[:, :, None] * c1 * .18
    atas = cv2.resize(np.clip(kecil, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.add(dasar, atas)
