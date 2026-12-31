"""Panggung HTML/GSAP (Chromium) + komposit per bingkai (OpenCV) -> pipa rawvideo ke FFmpeg."""
import base64, json, os, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np
from playwright.sync_api import sync_playwright
import rencana as R
import background_engine
import komposisi as K

DI_SINI = Path(__file__).resolve().parent
ASET = DI_SINI.parent / "assets"
W, H, FPS = R.W, R.H, R.FPS
# Toleransi off-by-one batas akhir: selisih <= 2 bingkai antara jumlah bingkai
# target (`n`) dan bingkai aktual sumber (pembulatan timebase/DURASI) dianggap
# selesai normal; sumber ditahan memakai bingkai terakhir, tanpa duplikasi besar.
EOF_TOLERANSI = 2


def _kunci(teks):
    """Sama dengan kunciTeks() di panggung: huruf/angka saja, huruf kecil."""
    return "".join(c for c in str(teks).lower() if c.isalnum())


def waktu_kata(s, kata):
    """{kunci_teks: [detik lokal tiap kata]} hanya bila teks muncul berurutan di .words.json."""
    if not kata:
        return {}
    jendela = [w for w in kata if s["mulai"] - 0.2 <= w["start"] < s["selesai"]]
    kunci = [_kunci(w.get("word", w.get("norm", ""))) for w in jendela]
    calon = [s.get("judul")] + list(s.get("teks") or [])
    for m in R.semua_mg(s):
        for v in (m.get("params") or {}).values():
            calon += v if isinstance(v, list) else [v]
    hasil = {}
    batas = s["selesai"] - s["mulai"] - 1.0      # teks harus sempat terbaca minimal 1 detik
    # baris yang tampil berurutan di layar; raksasa/tipografi hanya menampilkan `teks` bila ada
    utama = list(s.get("teks") or [])
    if not (utama and s.get("komposisi") in ("depth_sandwich", "kinetic_typo")):
        utama = [s.get("judul")] + utama
    utama = [x for x in utama if isinstance(x, str) and _kunci(x)]
    for teks in calon:
        if not isinstance(teks, str):
            continue
        kata_teks = [_kunci(x) for x in teks.split() if _kunci(x)]
        for bagian in [kata_teks] + [[x] for x in kata_teks]:
            n = len(bagian)
            for i in range(len(kunci) - n + 1 if n else 0):
                if kunci[i:i + n] == bagian:
                    saat = [round(max(0.0, w["start"] - s["mulai"]), 3) for w in jendela[i:i + n]]
                    if saat[-1] <= batas:
                        hasil.setdefault("".join(bagian), saat)
                    break
    baris_awal = [hasil[_kunci(x)][0] for x in utama if _kunci(x) in hasil]
    # sinkron hanya bila semua baris cocok dan urutannya sama; selain itu ritme biasa (urutan baca tidak terbalik)
    if len(baris_awal) != len(utama) or baris_awal != sorted(baris_awal):
        for teks in utama:
            for k in [_kunci(teks)] + [_kunci(x) for x in teks.split()]:
                hasil.pop(k, None)
    return hasil


def siapkan(plan, kata=None):
    """Salinan plan dengan kunci bantu untuk panggung; scene_plan asli tidak diubah."""
    adegan = [dict(s, _cutout=bool(R.perlu_cutout(s)), _tata=bool(R.pakai_tata(plan, s)), _waktu=waktu_kata(s, kata))
              for s in plan["adegan"]]
    return dict(plan, adegan=adegan)


def mode_visual(s):
    return s.get("mode_visual") or ("C" if s["komposisi"] == "split_screen" else
                                    "B" if s["komposisi"] in ("diorama_25d", "paper_collage", "kinetic_typo") else "A")


def _waktu_lokal(s, t):
    """(lok, dur) untuk keyframe; `_geser_lokal` menjaga timeline asli setelah voice marker."""
    geser = s.get("_geser_lokal", 0.0)
    return t - s["mulai"] + geser, s["selesai"] - s["mulai"] + geser


def tata_adegan(page, s, mask, ada_subtitle=False, turun_ok=False, termasuk_belakang=True, ulang=False):
    """Anti-tabrakan: susun peta area terlarang lalu minta panggung menempatkan elemen."""
    lok0, dur = _waktu_lokal(s, s["mulai"])
    lama = dur - lok0
    awal, akhir = min(0.6, lama / 2), max(lama - 0.5, lama / 2)
    waktu = [lok0 + awal + (akhir - awal) * k / 4 for k in range(5)]
    jarak = int(s.get("clearance", 40))
    geser = [K.transform_subjek(s, x, dur) for x in waktu]
    grid = K.np.zeros((K.GH, K.GW), K.np.uint8)
    bingkai = R.bingkai_aktif(s)
    mode = mode_visual(s)
    if bingkai:
        titik = waktu + [f.get("t", 0) for f in (s["bingkai_video"].get("rect") or [])]
        grid |= K.grid_kotak([K.keadaan_bingkai(s, x, dur) for x in titik], jarak)
        if (s.get("subjek") or {}).get("aktif") and mask is not None:
            grid |= K.peta(mask, geser, jarak)
    elif mode == "C":
        grid |= K.grid_kotak([{"x": 0, "y": 780, "w": W, "h": H - 780}], 0)
    elif mode == "A":
        dasar = mask if mask is not None else K.mask_perkiraan(s.get("subjek_pos"))
        grid |= K.peta(dasar, geser if mask is not None and turun_ok else [None], jarak)
    lap, bv = s.get("lapisan") or {}, s.get("bingkai_video") or {}
    info = {"id": s["id"], "grid": K.teks_grid(grid), "zona": lap.get("zona_teks") or s.get("zona_teks"),
            "cadang": [[65, 1270, 907, 1440]] if ada_subtitle else [],
            "lewati": ".kartu" if bingkai and bv.get("urutan") == "depan" else None,
            "termasuk_belakang": bool(termasuk_belakang), "turun_ok": bool(turun_ok), "ulang": bool(ulang)}
    return page.evaluate("i => tata(i)", info)["laporan"]


class Panggung:
    def __init__(self, plan, folder, matte_active=False):
        self.pw = sync_playwright().start()
        launch = {"args": ["--allow-file-access-from-files", "--force-color-profile=srgb"]}
        chrome = os.environ.get("HMS_CHROMIUM_PATH") or shutil.which("chromium") or shutil.which("chrome")
        if chrome: launch["executable_path"] = chrome
        self.b = self.pw.chromium.launch(**launch)
        self.page = self.b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        self.galat = []
        self.matte_active = bool(matte_active)
        self.page.on("pageerror", lambda e: self.galat.append(str(e)))
        self.page.goto((DI_SINI / "stage_template.html").as_uri())
        self.cdp = self.page.context.new_cdp_session(self.page)
        self.cdp.send("Emulation.setDefaultBackgroundColorOverride", {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
        ikon = {p.stem: p.read_text(encoding="utf-8") for p in (ASET / "svg-kit").glob("*.svg")}
        ikon.update({p.stem: p.read_text(encoding="utf-8") for p in (ASET / "icons").glob("*.svg")})
        ikon.update({p.stem: p.read_text(encoding="utf-8") for p in Path(folder).glob("*.svg")})
        gambar = {}
        for s in plan["adegan"]:
            if g := s.get("gambar"):
                jenis = "jpeg" if g.lower().endswith(("jpg", "jpeg")) else g.rsplit(".", 1)[1].lower()
                gambar[s["id"]] = f"data:image/{jenis};base64," + base64.b64encode((Path(folder) / g).read_bytes()).decode()
        self.page.evaluate("c => mulai(c)", {"adegan": plan["adegan"], "tema": {k: str(v) for k, v in R.tema(plan).items()},
                                             "benih": plan.get("benih", 7), "mati": plan["humor_mode"] == "mati", "ikon": ikon, "gambar": gambar,
                                             "matting": plan.get("matting", {"enabled": False}), "particles": plan.get("particles", "ambient-dust")})
        self.ambil = 0
        self.cek_galat()

    def cek_galat(self):
        if self.galat:
            raise RuntimeError("galat di panggung HTML: " + self.galat[0])

    def _potret(self, nama):
        self.page.evaluate("n => lapisan(n)", nama)
        data = self.cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True})["data"]
        rgba = cv2.imdecode(np.frombuffer(base64.b64decode(data), np.uint8), cv2.IMREAD_UNCHANGED)
        if rgba.shape[2] == 3:       # layar penuh tidak tembus pandang
            rgba = cv2.cvtColor(rgba, cv2.COLOR_BGR2BGRA)
        x, y, w, h = cv2.boundingRect(rgba[:, :, 3])
        return (x, y, rgba[y:y + h, x:x + w].copy()) if w else None

    def keadaan(self, t):
        return self.page.evaluate("t => render(t)", t)

    def potret(self, pisah):
        """`pisah`: lapisan belakang dipotret terpisah (subjek/bingkai harus berada di antaranya)."""
        if pisah:
            belakang = self._potret(["behind"])
            depan = self._potret(["front", "top"])
        else:
            belakang = None
            depan = self._potret(["behind", "front", "top"])
        self.ambil += 1
        return belakang, depan

    def bingkai(self, t):
        """Capture per frame so GSAP tweens and canvas particles remain animated.
        Mode A + matting needs a true behind-subject pass plus a combined foreground/top pass.
        Other modes are flattened into one transparent overlay for lower CPU cost.
        """
        st = self.keadaan(t)
        belakang, depan = self.potret(self.matte_active and st.get("visualMode") == "A" and st.get("matte"))
        return st, belakang, depan, None

    def tutup(self):
        # Idempotent cleanup: constructor/render failures must not leave Chromium alive.
        browser = getattr(self, "b", None)
        runtime = getattr(self, "pw", None)
        self.b = None
        self.pw = None
        try:
            if browser is not None:
                browser.close()
        finally:
            if runtime is not None:
                runtime.stop()


def tempel(dasar, lapis):
    if lapis is None:
        return
    x, y, bgra = lapis
    h, w = bgra.shape[:2]
    x0,y0=max(0,x),max(0,y); x1,y1=min(dasar.shape[1],x+w),min(dasar.shape[0],y+h)
    if x1<=x0 or y1<=y0:return
    sx0,sy0=x0-x,y0-y;sx1,sy1=sx0+(x1-x0),sy0+(y1-y0)
    src=bgra[sy0:sy1,sx0:sx1];roi=dasar[y0:y1,x0:x1]
    a=cv2.merge([src[:,:,3]]*3)
    roi[:]=cv2.add(cv2.multiply(src[:,:,:3],a,scale=1/255),cv2.multiply(roi,255-a,scale=1/255))


def kamera(img, k, cy=760):
    z = k["z"]
    M = np.float32([[z, 0, (1 - z) * W / 2 + k["dx"]], [0, z, (1 - z) * cy + k["dy"]]])
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return cv2.blur(out, (k["blur"], 1)) if k["blur"] > 2 else out


def kaca(img, rect):
    """Glassmorphism: buramkan video di balik kartu (browser tidak melihat video)."""
    x, y, w, h, r, a = rect
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(W, int(x + w)), min(H, int(y + h))
    if x1 - x0 < 2 or y1 - y0 < 2 or a <= 0:
        return
    roi = img[y0:y1, x0:x1]
    kecil = cv2.resize(roi, (max(1, (x1 - x0) // 6), max(1, (y1 - y0) // 6)), interpolation=cv2.INTER_AREA)
    buram = cv2.resize(cv2.GaussianBlur(kecil, (0, 0), 4), (x1 - x0, y1 - y0))
    m = np.zeros(roi.shape[:2], np.uint8)
    r = int(min(r, w / 2, h / 2))
    ox, oy, w, h = int(x) - x0, int(y) - y0, int(w), int(h)
    cv2.rectangle(m, (ox + r, oy), (ox + w - r, oy + h), 255, -1)
    cv2.rectangle(m, (ox, oy + r), (ox + w, oy + h - r), 255, -1)
    for cx, cy in ((ox + r, oy + r), (ox + w - r, oy + r), (ox + r, oy + h - r), (ox + w - r, oy + h - r)):
        cv2.circle(m, (cx, cy), r, 255, -1)
    m = cv2.merge([cv2.convertScaleAbs(m, alpha=a)] * 3)
    roi[:] = cv2.add(cv2.multiply(buram, m, scale=1 / 255), cv2.multiply(roi, 255 - m, scale=1 / 255))


def _subjek_depan(out, frame, st, alpha, s, tema, lok, dur):
    """L4: cutout subjek (grade halus, transform keyframe, efek tepi) di atas `out`."""
    k = st["kamera"]
    subjek=kamera(frame,k)
    a=kamera(alpha,k)
    # Natural subtle color grade + fine unsharp mask on foreground subject.
    soft=cv2.GaussianBlur(subjek,(0,0),1.0)
    subjek=cv2.addWeighted(subjek,1.12,soft,-.12,0)
    if st.get("grade"):
        subjek=np.clip((subjek.astype(np.float32)-127.5)*float(st["grade"].get("contrast",1.04))+127.5,0,255).astype(np.uint8)
    tr = K.transform_subjek(s, lok, dur) if s else None
    subjek, a = K.ubah(subjek, tr), K.ubah(a, tr, alpha=True)
    tepi = K.tepi_dari_adegan(s) if s else None
    K.tepi_belakang(out, a, tepi, tema, bool(s and (s.get("subjek") or {}).get("bayang")))
    if tepi is None:
        # Rim-light halo behind the cutout, kept subtle to avoid a pasted-on look.
        halo=cv2.GaussianBlur(a,(0,0),10)
        dilated=cv2.dilate(a,np.ones((7,7),np.uint8),iterations=1)
        edge=np.clip(halo.astype(np.int16)-dilated.astype(np.int16),0,72).astype(np.uint8)
        tint=np.zeros_like(out);tint[:]=[176,168,255]
        out=cv2.add(out,cv2.multiply(tint,cv2.merge([edge]*3),scale=1/255))
    out = K.tempel_subjek(out, subjek, a)
    K.tepi_depan(out, a, tepi, tema)
    return out


def komposit(frame, st, belakang, depan, top, alpha, far, s=None, tema=None, lok=0.0, dur=1.0):
    k = st["kamera"]
    mode=st.get("visualMode", "A")
    bv = (s or {}).get("bingkai_video") or {}
    pakai_bingkai = bool(st.get("bingkai")) and bool(bv.get("aktif"))
    st_b = K.keadaan_bingkai(s, lok, dur) if pakai_bingkai else None
    cutout_bingkai = kamera(alpha, k) if pakai_bingkai and alpha is not None and bv.get("sumber") == "cutout" else None
    if pakai_bingkai:
        # L1 latar jauh -> L2/L3 belakang -> bingkai video -> subjek cutout (bila diminta)
        out = far.copy()
        tempel(out, belakang)
        if bv.get("urutan") != "depan":
            K.gambar_bingkai(out, kamera(frame, k), st_b, s, tema, cutout_bingkai)
        if (s.get("subjek") or {}).get("aktif") and alpha is not None:
            out = _subjek_depan(out, frame, st, alpha, s, tema, lok, dur)
    elif mode == "B" or st["mode"] == "tersembunyi":
        out = far.copy()
        tempel(out, belakang)
    elif mode == "C" or st["mode"] == "bawah":
        out = far.copy()
        video=kamera(frame,k)
        # Split composition: visual panel uses upper safe area; speaker stays in lower panel.
        h = H - 780
        y = int(np.clip(st["fokus"] * H - h * .42, 0, H - h))
        panel=cv2.resize(video[y:y+h],(W,H-780),interpolation=cv2.INTER_AREA)
        out[780:] = panel
        tempel(out, belakang)
    elif st.get("matte") and alpha is not None:
        out=far.copy()
        tempel(out,belakang)
        out = _subjek_depan(out, frame, st, alpha, s, tema, lok, dur)
    else:
        # Fallback aman (tanpa mask): latar asli; hanya zoom-in yang tetap boleh.
        tr = K.transform_subjek(s, lok, dur) if s else None
        out=kamera(frame, dict(k, z=k["z"] * max(1.0, tr[2])) if tr else k)
        tempel(out,belakang)
    if st.get("grade"):
        grade = st["grade"]
        contrast = float(np.clip(grade.get("contrast", 1.0), .75, 1.35))
        out = np.clip((out.astype(np.float32) - 127.5) * contrast + 127.5, 0, 255).astype(np.uint8)
        hsv = cv2.cvtColor(out, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * float(np.clip(grade.get("saturation", 1.0), .5, 1.5)), 0, 255)
        out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        warmth = float(np.clip(grade.get("warmth", 0.0), -20, 20))
        if warmth:
            out = np.clip(out.astype(np.float32) + np.array([-warmth, 0, warmth], dtype=np.float32), 0, 255).astype(np.uint8)
    for rect in st["kaca"]:
        kaca(out, rect)
    tempel(out, depan)
    if pakai_bingkai and bv.get("urutan") == "depan":
        K.gambar_bingkai(out, kamera(frame, k), st_b, s, tema, cutout_bingkai)
    tempel(out, top)
    # FX v5.4: RGB split (glitch) dan vignette pulse, dihitung di kompositor.
    if st.get("rgbSplit", 0) > 0.3:
        sh = float(np.clip(st["rgbSplit"], 0, 24)) * 0.5
        b, g, r = out[:, :, 0], out[:, :, 1], out[:, :, 2]
        r2 = cv2.warpAffine(r, np.float32([[1, 0, sh], [0, 1, 0]]), (out.shape[1], out.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        b2 = cv2.warpAffine(b, np.float32([[1, 0, -sh], [0, 1, 0]]), (out.shape[1], out.shape[0]), borderMode=cv2.BORDER_REPLICATE)
        out = cv2.merge([b2, g, r2])
    if st.get("vignettePulse", 0) > 0.01:
        a = float(np.clip(st["vignettePulse"], 0, 1)) * 0.6
        hh, ww = out.shape[:2]
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        d = np.sqrt(((xx - ww / 2) / (ww / 2)) ** 2 + ((yy - hh / 2) / (hh / 2)) ** 2)
        mask = np.clip(1 - a * np.clip(d - 0.55, 0, 1) / 0.45, 0, 1)[:, :, None]
        out = (out.astype(np.float32) * mask).astype(np.uint8)
    if st.get("flash", 0) > 0:
        a = float(np.clip(st["flash"], 0, 1))
        out = cv2.addWeighted(out, 1.0 - a, np.full_like(out, 255), a, 0)
    return out


def buka_video(jalur):
    vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"
    return subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(jalur), "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                            stdout=subprocess.PIPE, bufsize=W * H * 3)


def vignet():
    img = cv2.imread(str(ASET / "textures" / "vignette_overlay.png"), cv2.IMREAD_UNCHANGED)
    return None if img is None else cv2.merge([255 - img[:, :, 3]] * 3)


def render_bingkai(plan, folder, video, matte, ambil_detik=None, progres=print, kata=None, laporan=None, ada_subtitle=False):
    """Generator bingkai BGR (waktu yang dipotong dilewati). ambil_detik: hanya bingkai pada detik itu."""
    simpan = R.simpan(plan)
    pang = None
    dec = None
    # Start decoder first, then browser; if either initialization fails, clean up
    # whichever resource was successfully created.
    try:
        dec = buka_video(video)
        pang = Panggung(siapkan(plan, kata), folder, matte_active=matte is not None)
    except BaseException:
        if pang is not None:
            try: pang.tutup()
            except Exception: pass
        if dec is not None:
            try: dec.kill()
            except Exception: pass
        raise
    vig, terakhir, lalu_matte = vignet(), None, None
    accent=R.tema(plan)["aksen"].lstrip("#")
    try: rgb=tuple(int(accent[i:i+2],16) for i in (4,2,0))
    except Exception: rgb=(120,130,210)
    matcfg=plan.get("matting",{}); far=background_engine.latar(matcfg.get("background","dark-textured"),rgb,plan.get("benih",7))
    tema = R.tema(plan)
    adegan = {s["id"]: s for s in plan["adegan"]}
    aksen_bgr = [K.warna_bgr("var(--aksen)", tema), K.warna_bgr("var(--aksen2)", tema)]
    periksa, sid_lalu, ditata, awal = K.PemeriksaMask(), None, set(), None
    laporan = [] if laporan is None else laporan

    def catat(sid, pesan):
        for p in pesan:
            laporan.append(f"adegan {sid}: {p}")
    n = int(round(plan["durasi"] * FPS))
    target_output = 1 if ambil_detik is not None else sum(int(round((b-a)*FPS)) for a,b in simpan)
    yielded = 0
    if ambil_detik is not None:
        n = min(n, int(round(ambil_detik * FPS)) + 1)
    try:
        for i in range(n):
            buf = dec.stdout.read(W * H * 3)
            if len(buf) != W * H * 3:
                # EOF: sumber kehabisan bingkai lebih awal dari `n` karena pembulatan
                # timebase/DURASI (off-by-one). Dalam toleransi, tahan bingkai
                # terakhir agar render selesai normal; di luar toleransi, tetap gagal
                # supaya timebase diperiksa.
                if terakhir is not None and (n - i) <= EOF_TOLERANSI:
                    buf = None
                else:
                    raise RuntimeError(f"EOF video pada frame {i}/{n}; selisih melebihi toleransi {EOF_TOLERANSI} bingkai. Periksa DURASI/timebase.")
            if buf is not None:
                terakhir = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            t = i / FPS
            dipakai = any(a - 1e-6 <= t < b - 1e-6 for a, b in simpan)
            # bingkai pertama adegan disimpan agar tata letak pratinjau = render penuh
            kini = next((x["id"] for x in plan["adegan"] if x["mulai"] - 1e-6 <= t < x["selesai"] - 1e-6), None)
            if dipakai and (awal is None or awal[0] != kini):
                awal = (kini, i, terakhir)
            if ambil_detik is not None:
                if i != n - 1:
                    continue
            elif not dipakai:
                continue
            st = pang.keadaan(t)
            s = adegan.get(st.get("id"))
            baru = s is not None and R.pakai_tata(plan, s)
            lok, dur = _waktu_lokal(s, t) if s else (0.0, 1.0)
            if st.get("id") != sid_lalu:
                periksa.reset()
                sid_lalu = st.get("id")
            alpha = None
            if st["matte"] and matte:        # matting SELEKTIF: hanya adegan yang butuh cutout
                if st.get("id") != lalu_matte:
                    matte.reset()
                    lalu_matte = st.get("id")
                alpha = matte.alpha(terakhir,index=i)
                if baru and alpha is not None:
                    sudah_gagal = periksa.gagal
                    alpha = periksa.periksa(alpha)
                    if periksa.gagal and not sudah_gagal:
                        catat(s["id"], [f"mask kurang bersih ({periksa.alasan}); memakai latar asli"])
                        if s["id"] in ditata:
                            catat(s["id"], tata_adegan(pang.page, s, None, ada_subtitle, ulang=True))
                            st["kaca"] = pang.page.evaluate("i => kacaKini(i)", s["id"])
            gabung = alpha is not None and st.get("visualMode") == "A" and not st.get("bingkai")
            if baru and s["id"] not in ditata:
                mask = None
                if matte and mode_visual(s) == "A":
                    if awal and awal[0] == s["id"] and awal[1] == i and alpha is not None:
                        mask = alpha
                    elif awal and awal[0] == s["id"] and not periksa.gagal:
                        matte.reset()
                        mask = K.PemeriksaMask().periksa(matte.alpha(awal[2], index=awal[1]))
                        matte.reset()
                        lalu_matte = None
                        if st["matte"] and alpha is not None:
                            alpha = matte.alpha(terakhir, index=i)
                            lalu_matte = s["id"]
                catat(s["id"], tata_adegan(pang.page, s, mask, ada_subtitle, turun_ok=gabung,
                                           termasuk_belakang=not gabung and not st.get("bingkai")))
                ditata.add(s["id"])
                st["kaca"] = pang.page.evaluate("i => kacaKini(i)", s["id"])
            elif baru and gabung:
                grid = K.teks_grid(K.peta(alpha, [K.transform_subjek(s, lok, dur)], 0))
                turun = pang.page.evaluate("i => cekTurun(i)", {"id": s["id"], "grid": grid})["laporan"]
                if turun:
                    catat(s["id"], turun)
                    st["kaca"] = pang.page.evaluate("i => kacaKini(i)", s["id"])
            if s and st.get("bingkai"):
                pang.page.evaluate("a => bingkaiKini(a[0], a[1])", [s["id"], K.keadaan_bingkai(s, lok, dur)])
            bel, dep = pang.potret(bool(st.get("bingkai")) or (pang.matte_active and st.get("visualMode") == "A" and st.get("matte")))
            latar = far
            for jenis in (((s or {}).get("lapisan") or {}).get("latar_gerak") or []):
                latar = background_engine.gerak(latar, jenis, t, *aksen_bgr, seed=plan.get("benih", 7))
            out = komposit(terakhir, st, bel, dep, None, alpha, latar, s, tema, lok, dur)
            if vig is not None:
                out = cv2.multiply(out, vig, scale=1 / 255)
            if i % 150 == 0:
                progres(f"  bingkai {i}/{n}")
            yield out
            yielded += 1
        if yielded != target_output:
            raise RuntimeError(f"Jumlah frame keep tidak cocok: {yielded}, target {target_output}. Render dibatalkan untuk mencegah tail bocor.")
    finally:
        # Always release Chromium and FFmpeg decoder even if pageerror checking
        # itself raises; cleanup errors must not mask the original render error.
        page_error = None
        try:
            pang.cek_galat()
        except Exception as exc:
            page_error = exc
        finally:
            try:
                progres(f"  tangkapan layer browser: {pang.ambil} (animasi diperbarui setiap frame)")
            finally:
                try:
                    pang.tutup()
                finally:
                    if dec.poll() is None:
                        dec.kill()
                    try:
                        dec.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        dec.kill()
                        dec.wait()
        if page_error is not None:
            raise page_error
