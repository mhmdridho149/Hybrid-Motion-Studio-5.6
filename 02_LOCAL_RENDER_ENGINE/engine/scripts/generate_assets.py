#!/usr/bin/env python3
"""Membuat tekstur, svg-kit, dan SFX dasar legacy; sfx_synth.py membuat katalog produksi 11 efek.
Pakai: python generate_assets.py [--paksa]   (berkas yang sudah ada tidak ditimpa)"""
import sys, wave
from pathlib import Path
import numpy as np
from PIL import Image

ASET = Path(__file__).resolve().parent.parent / "assets"
SR = 48000


def t_(d):
    return np.arange(int(SR * d)) / SR


def lowpass(x, fc):
    """Filter satu kutub; fc boleh larik (frekuensi berubah terhadap waktu)."""
    a = 1 - np.exp(-2 * np.pi * np.broadcast_to(fc, x.shape) / SR)
    y, s = np.empty_like(x), 0.0
    for i in range(len(x)):
        s += a[i] * (x[i] - s)
        y[i] = s
    return y


def whoosh(d, lo, hi, seed):
    t = t_(d)
    n = np.random.default_rng(seed).standard_normal(len(t))
    f = lo + (hi - lo) * np.sin(np.pi * t / d) ** 2
    return (lowpass(n, f) - lowpass(n, f * .25)) * np.sin(np.pi * t / d) ** 2


def bunyi():
    rng = np.random.default_rng(11)
    t = t_(.14)
    pop = np.sin(2 * np.pi * np.cumsum(260 + 560 * np.exp(-t * 45)) / SR) * np.exp(-t * 30)
    t = t_(.045)
    klik = (rng.standard_normal(len(t)) * np.exp(-t * 320) + .4 * np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 160))
    t = t_(.42)
    n = rng.standard_normal(len(t))
    butir = np.repeat(rng.random(len(t) // 240 + 1) ** 3, 240)[:len(t)]
    sobek = (n - lowpass(n, 1400)) * butir * np.minimum(t / .02, 1) * np.exp(-t * 6)
    t = t_(.05)
    tik = np.sin(2 * np.pi * 1750 * t) * np.exp(-t * 110)
    t = t_(.7)
    hantam = np.sin(2 * np.pi * np.cumsum(42 + 68 * np.exp(-t * 14)) / SR) * np.exp(-t * 6.5)
    return {"whoosh_soft": (whoosh(.55, 300, 2200, 3), .45), "whoosh_fast": (whoosh(.3, 600, 5200, 4), .6),
            "pop_card": (pop, .55), "type_click": (klik, .4), "paper_tear": (sobek, .5),
            "counter_tick": (tik, .35), "impact_low": (hantam, .75)}


def tulis_wav(p, x, puncak):
    fade = min(240, len(x) // 4)
    x = x.copy()
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    x = x / (np.abs(x).max() or 1) * puncak
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def tekstur(paksa):
    d = ASET / "textures"
    d.mkdir(parents=True, exist_ok=True)
    if paksa or not (d / "paper_grain.png").exists():
        rng = np.random.default_rng(5)
        halus = rng.normal(0, 9, (512, 512))
        serat = np.asarray(Image.fromarray((rng.random((64, 512)) * 255).astype(np.uint8)).resize((512, 512), Image.BILINEAR), float)
        g = np.clip(238 + halus + (serat - 128) * .07, 0, 255).astype(np.uint8)
        Image.fromarray(g, "L").save(d / "paper_grain.png", optimize=True)
    if paksa or not (d / "vignette_overlay.png").exists():
        y, x = np.mgrid[0:1920, 0:1080].astype(float)
        r = np.sqrt(((x - 540) / 540) ** 2 + ((y - 960) / 960) ** 2)
        a = np.clip((r - .62) / .75, 0, 1) ** 1.6 * 150
        img = np.zeros((1920, 1080, 4), np.uint8)
        img[..., 3] = a.astype(np.uint8)
        Image.fromarray(img, "RGBA").save(d / "vignette_overlay.png", optimize=True)


G = 'fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"'
SVG = {
    "bingkai_ponsel": (200, 360, f'<rect x="10" y="10" width="180" height="340" rx="34" {G} stroke-width="10"/><path d="M75 30h50M80 330h40" {G} stroke-width="10"/>'),
    "panah_sketsa": (240, 140, f'<path d="M14 112C60 40 130 24 214 58" {G} stroke-width="11"/><path d="M178 24l40 34-48 20" {G} stroke-width="11"/>'),
    "lingkaran_sorot": (300, 160, f'<path d="M232 30C150-4 30 18 16 78s74 76 146 68 130-40 120-82S206 8 108 22" {G} stroke-width="10"/>'),
    "badge_bintang": (200, 200, '<path fill="currentColor" d="M100 8l22 22 30-6 8 30 28 12-10 30 16 26-26 17 1 31-31 3-14 28-24-19-24 19-14-28-31-3 1-31-26-17 16-26-10-30 28-12 8-30 30 6z"/><path d="M64 102l26 26 48-54" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>'),
    "ikon_grafik": (200, 200, f'<path d="M24 20v156h156" {G} stroke-width="12"/><path d="M52 140l36-42 30 24 50-68" {G} stroke-width="14"/><path d="M138 52h32v32" {G} stroke-width="12"/>'),
    "gelombang_suara": (240, 140, f'<path d="M16 58v24M48 36v68M80 14v112M112 44v52M144 24v92M176 48v44M208 62v16" {G} stroke-width="16"/>'),
    "lampu_ide": (200, 200, f'<path d="M70 128c-24-18-32-46-20-72 20-40 80-40 100 0 12 26 4 54-20 72-6 6-8 12-8 22H78c0-10-2-16-8-22zM80 170h40M88 188h24" {G} stroke-width="11"/>'),
    "jam": (200, 200, f'<circle cx="100" cy="100" r="82" {G} stroke-width="13"/><path d="M100 52v50l34 22" {G} stroke-width="13"/>'),
    "buku": (220, 180, f'<path d="M110 34C84 14 48 14 18 24v128c30-10 66-8 92 12 26-20 62-22 92-12V24c-30-10-66-10-92 10v130" {G} stroke-width="11"/>'),
    "hati": (200, 190, f'<path d="M100 170C20 116 12 74 30 46c18-28 56-22 70 8 14-30 52-36 70-8 18 28 10 70-70 124z" {G} stroke-width="13"/>'),
    "target": (200, 200, f'<circle cx="100" cy="100" r="84" {G} stroke-width="11"/><circle cx="100" cy="100" r="50" {G} stroke-width="11"/><circle cx="100" cy="100" r="15" fill="currentColor"/>'),
    "tanda_tanya": (160, 200, f'<path d="M44 58c2-52 80-52 76 0-2 30-40 32-40 74" {G} stroke-width="18"/><circle cx="80" cy="174" r="13" fill="currentColor"/>'),
}


def buat(paksa=False):
    (ASET / "sfx").mkdir(parents=True, exist_ok=True)
    (ASET / "svg-kit").mkdir(parents=True, exist_ok=True)
    for nama, (x, puncak) in bunyi().items():
        p = ASET / "sfx" / f"{nama}.wav"
        if paksa or not p.exists():
            tulis_wav(p, x, puncak)
    for nama, (w, h, isi) in SVG.items():
        p = ASET / "svg-kit" / f"{nama}.svg"
        if paksa or not p.exists():
            p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{isi}</svg>\n', encoding="utf-8")
    tekstur(paksa)


if __name__ == "__main__":
    buat("--paksa" in sys.argv)
    print("Aset siap di", ASET)
