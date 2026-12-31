"""Loader, validator, timebase helpers, dan arsip reusable SVG untuk scene_plan 5.6; menerima rencana v3/v4/5.x lama."""
import json, math, re, xml.etree.ElementTree as ET
from pathlib import Path
import skema

W, H, FPS = 1080, 1920, 30
SAFE = (65, 269, 907, 1440)
KOMPOSISI = ("aroll", "floating_card", "depth_sandwich", "split_screen", "diorama_25d", "paper_collage", "kinetic_typo", "video_frame")
PENUH = ("diorama_25d", "paper_collage", "kinetic_typo")
_T = {
 "motivasi":("#141026","#4a2545","rgba(24,18,40,.62)","#fff8ef","#ffb13d","#ff5d73",34,3,.5),
 "edukasi":("#0c1b33","#14406b","rgba(10,28,52,.66)","#f3f9ff","#3ddc97","#4cc9f0",24,3,.4),
 "dokumenter":("#16130e","#3b3022","rgba(26,21,14,.68)","#f5ecd9","#d9a441","#b5533c",6,2,.55),
 "dongeng":("#1d1a4a","#5b3f8c","rgba(40,30,90,.62)","#fffaf0","#ffd166","#7bdff2",44,5,.45),
 "promo":("#111111","#2b2b2b","rgba(18,18,18,.66)","#ffffff","#ff6b2c","#ffe04b",28,4,.5),
 "hening":("#0f1418","#263640","rgba(16,24,30,.68)","#eef3f5","#9fc3c9","#d8c9a7",20,2,.35)}
KUNCI_TEMA = ("bg","bg2","kartu","teks","aksen","aksen2","sudut","garis","bayang")
FX_IDS = {"FX_PUNCH_IN","FX_DRIFT_25D","FX_WHIP_PAN","FX_FLASH_CUT","FX_FILM_GRADE","FX_BG_DEPTH","FX_ZOOM_BREATHE","FX_PARALLAX_TILT","FX_SHAKE_SOFT","FX_RGB_SPLIT","FX_VIGNETTE_PULSE",
          "FX_SUBJECT_SLIDE","FX_SUBJECT_ZOOM_POP","FX_SUBJECT_GLOW_RIM","FX_FRAME_FLOAT"}
MG_IDS = {"MG_HOOK_BANNER","MG_VOX_CUTOUT","MG_KINETIC_SUB","MG_STAT_COUNTER","MG_CALLOUT_PIN","MG_LOWER_THIRD","MG_DUST_PARTICLES","MG_PAPER_GRAIN","MG_GLASS_CARD","MG_PHONE_MOCKUP","MG_PROGRESS","MG_HIGHLIGHT","MG_ICON_PROP","MG_TICKER","MG_QUOTE_CARD","MG_BEFORE_AFTER","MG_CHECKLIST","MG_ARROW_FLOW","MG_COUNTDOWN","MG_CTA_BUTTON","MG_TIMELINE_STRIP","MG_KEYWORD_PILL",
          "MG_FRAME_CHROME","MG_KINETIC_TITLE","MG_WORD_STAGGER","MG_MASK_REVEAL","MG_SUBJECT_CALLOUT","MG_CAPTION_STRIP"}
PARTIKEL = ("ambient-dust","digital-pulse","bokeh-night","rain-mist","rising-sparks","sakura-petals","starfield","ember-glow","tech-grid","snow-soft")
TRANSISI = {"potong","pudar","whip","wipe","slide","iris","glitch","liquid","morph","zoom_blur","slide_up","dissolve_soft"}
# MG yang menerima daftar teks pendek sebagai parameter (didokumentasikan di asset-library.md).
MG_DAFTAR = {("MG_TICKER","items"),("MG_CHECKLIST","items"),("MG_ARROW_FLOW","items"),("MG_KEYWORD_PILL","items"),
             ("MG_TIMELINE_STRIP","labels"),("MG_WORD_STAGGER","items")}
SFX_IDS = ("whoosh_soft","whoosh_fast","pop_card","type_click","impact_low","wisdom_chime","shimmer","ambient_room_tone",
           "rising_sparks","paper_tear","counter_tick","riser_soft","whoosh_deep","chime_rise")
FX_SUBJEK = ("FX_SUBJECT_SLIDE","FX_SUBJECT_ZOOM_POP","FX_SUBJECT_GLOW_RIM")
BINGKAI_BAWAAN = {"t":0.0,"x":0.07,"y":0.18,"w":0.77,"h":0.42,"r":28,"rot":0}
MG_TEKS_DEPAN = ("MG_FRAME_CHROME","MG_DUST_PARTICLES","MG_PAPER_GRAIN")  # dekorasi, bukan teks
SVG_TAGS = {"svg","g","path","rect","circle","ellipse","line","polyline","polygon","defs","linearGradient","radialGradient","stop","clipPath","mask","filter","feGaussianBlur","feOffset","feBlend","feColorMatrix","feComponentTransfer","feFuncA","feFuncR","feFuncG","feFuncB","feDropShadow","text","tspan","use"}
GSAP_PROPS = {"x","y","rotation","scale","scaleX","scaleY","opacity","autoAlpha","transformOrigin","strokeDashoffset","strokeDasharray","duration","ease"}


def tema(plan):
    t = dict(zip(KUNCI_TEMA, _T[plan.get("tema", "motivasi")]))
    t["font"] = "'Inter Studio', 'Segoe UI', sans-serif"
    t.update(plan.get("tema_override", {}))
    return t


def baca(jalur):
    p = Path(jalur)
    if not p.is_file(): raise SystemExit(f"scene_plan tidak ditemukan: {p}")
    try: return json.loads(p.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e: raise SystemExit(f"{p.name} bukan JSON yang valid: {e}")


def bulatkan(potong): return [(round(a * FPS) / FPS, round(b * FPS) / FPS) for a,b in potong]


def geser(t, potong): return t - sum(max(0.0, min(t,b)-a) for a,b in potong)


def simpan(plan):
    out, awal = [], 0.0
    for a,b in bulatkan(plan.get("potong", [])):
        if a > awal: out.append((awal,a))
        awal = b
    if plan["durasi"] > awal: out.append((awal,plan["durasi"]))
    return out


def _svg_errors(svg):
    errs=[]
    try: root=ET.fromstring(svg)
    except ET.ParseError as exc: return [f"SVG tidak valid: {exc}"]
    if root.tag.split("}")[-1] != "svg": errs.append("elemen akar custom_visual harus <svg>")
    for node in root.iter():
        tag=node.tag.split("}")[-1]
        if tag not in SVG_TAGS: errs.append(f"elemen SVG tidak diizinkan: <{tag}>")
        for key,val in node.attrib.items():
            name=key.split("}")[-1].lower(); value=str(val)
            if name.startswith("on"): errs.append(f"atribut event dilarang: {key}")
            if name in ("href","xlink:href") and not value.startswith("#"): errs.append("tautan eksternal dalam SVG dilarang")
            if re.search(r"javascript:|data:|@import|expression\s*\(|url\s*\(\s*['\"]?(?!#)", value, re.I):
                errs.append(f"referensi eksternal/eksekusi tidak diizinkan pada atribut {key}")
        if node.text and re.search(r"<script|javascript:",node.text,re.I): errs.append("konten skrip dalam SVG dilarang")
    if not root.attrib.get("viewBox"): errs.append("custom_visual SVG harus memiliki viewBox")
    return errs


def _gsap_errors(items, label):
    errs=[]
    for i,g in enumerate(items or []):
        at=f"{label}[{i}]"
        target=g.get("target","")
        if not re.fullmatch(r"(?:\.[A-Za-z][\w-]*|#[A-Za-z][\w-]*)(?:\s+(?:\.[A-Za-z][\w-]*|#[A-Za-z][\w-]*))?",target):
            errs.append(f"{at}.target harus selector class/id sederhana")
        for field in ("dari","ke"):
            props=g.get(field,{})
            if not isinstance(props,dict): errs.append(f"{at}.{field} harus objek"); continue
            unknown=set(props)-GSAP_PROPS
            if unknown: errs.append(f"{at}.{field}: properti tidak didukung {sorted(unknown)}")
            for key,val in props.items():
                if isinstance(val,(int,float)) and not math.isfinite(val): errs.append(f"{at}.{field}.{key}: angka tidak sah")
                elif not isinstance(val,(int,float,str)): errs.append(f"{at}.{field}.{key}: tipe tidak didukung")
        if g.get("ease") and not re.fullmatch(r"[A-Za-z0-9_.()]+",g["ease"]): errs.append(f"{at}.ease tidak valid")
    return errs


def adalah_56(plan): return plan.get("version") == "5.6"


def semua_mg(s):
    lap = s.get("lapisan") or {}
    return list(s.get("mg", [])) + list(lap.get("mg_belakang", [])) + list(lap.get("mg_depan", []))


def bingkai_aktif(s):
    return bool((s.get("bingkai_video") or {}).get("aktif"))


def perlu_cutout(s):
    """Adegan yang hasilnya bergantung pada alpha matte subjek."""
    lap, bv = s.get("lapisan") or {}, s.get("bingkai_video") or {}
    return (s.get("komposisi") == "depth_sandwich" or bool((s.get("subjek") or {}).get("aktif"))
            or (bv.get("aktif") and bv.get("sumber") == "cutout") or lap.get("mode_video") == "cutout"
            or any(f.get("id") == "FX_BG_DEPTH" or f.get("id") in FX_SUBJEK for f in s.get("fx", [])))


def pakai_tata(plan, s):
    """Anti-tabrakan aktif hanya untuk plan 5.6 atau adegan yang memakai field tata letak 5.6."""
    return adalah_56(plan) or any(k in s for k in ("zona_teks", "clearance", "subjek_pos", "bingkai_video", "lapisan")) \
        or bool((s.get("subjek") or {}).get("aktif"))


def _cek_56(p, s, folder, cek, w, di):
    """Aturan silang field 5.6. Semua field opsional; rencana lama tidak tersentuh."""
    k, dur = s["komposisi"], s["selesai"] - s["mulai"]
    sub, lap, bv = s.get("subjek") or {}, s.get("lapisan") or {}, s.get("bingkai_video") or {}
    asli = lap.get("mode_video") == "asli"
    if asli:
        cek(k != "depth_sandwich", f"{di}: depth_sandwich butuh cutout; lapisan.mode_video='asli' bertentangan")
        cek(not sub.get("aktif"), f"{di}: subjek.aktif butuh cutout; lapisan.mode_video='asli' bertentangan")
        cek(not lap.get("mg_belakang"), f"{di}: mg_belakang butuh cutout; lapisan.mode_video='asli' akan menutupi subjek")
        cek(not any(f.get("id") in FX_SUBJEK for f in s.get("fx", [])), f"{di}: FX_SUBJECT_* butuh mode_video cutout")
        if lap.get("latar_gerak") and not bv.get("aktif"): w.append(f"{di}: latar_gerak tidak terlihat saat mode_video='asli'")
    if perlu_cutout(s) and p.get("matting", {}).get("enabled") is False:
        w.append(f"{di}: butuh cutout tetapi matting.enabled=false; engine memakai latar asli (gerak/tepi subjek hilang)")
    if lap.get("latar_gerak") and k in ("diorama_25d", "paper_collage"):
        w.append(f"{di}: latar_gerak tertutup latar {k}")
    for label, frames in (("subjek.pos", sub.get("pos", [])), ("bingkai_video.rect", bv.get("rect", []))):
        t = [f.get("t", 0) for f in frames]
        cek(t == sorted(t) and len(t) == len(set(t)), f"{di}: {label} harus urut waktu tanpa t ganda")
        cek(not t or t[-1] <= dur + 1e-6, f"{di}: {label}.t melewati durasi adegan ({dur:.2f} dtk)")
    if sub.get("aktif"):
        for f in sub.get("pos", []):
            if f.get("y", .62) + .38 * f.get("skala", 1.0) < 0.995:
                w.append(f"{di}: subjek.pos t={f.get('t')}: potongan bawah badan akan terlihat (naikkan y atau skala sampai y+0.38*skala >= 1)")
                break
    if "bingkai_video" in s:
        cek(k not in PENUH, f"{di}: bingkai_video tidak dipakai pada komposisi layar penuh {k}")
    if k == "video_frame":
        cek(bv.get("aktif", True) is not False, f"{di}: komposisi video_frame tidak boleh bingkai_video.aktif=false")
        if not bv.get("rect"): w.append(f"{di}: video_frame tanpa bingkai_video.rect; engine memakai bingkai bawaan")
    if bv.get("aktif") and sub.get("aktif") and bv.get("sumber", "asli") == "asli":
        w.append(f"{di}: bingkai_video sumber 'asli' bersama subjek.aktif menampilkan pembicara dua kali; pilih salah satu")
    if bv.get("aktif"):
        for f in bv.get("rect", []):
            cek(f["x"] + f["w"] <= 1.0001 and f["y"] + f["h"] <= 1.0001, f"{di}: bingkai_video.rect keluar kanvas (x+w dan y+h <= 1)")
            px = (f["x"] * W, f["y"] * H, (f["x"] + f["w"]) * W, (f["y"] + f["h"]) * H)
            if px[0] < SAFE[0] - 1 or px[1] < SAFE[1] - 1 or px[2] > SAFE[2] + 1 or px[3] > SAFE[3] + 1:
                w.append(f"{di}: bingkai_video di luar zona aman x 65-907, y 269-1440")
                break
    elif any(m["id"] == "MG_FRAME_CHROME" for m in semua_mg(s)) and k != "video_frame":
        cek(False, f"{di}: MG_FRAME_CHROME butuh bingkai_video.aktif=true")
    if any(f.get("id") == "FX_FRAME_FLOAT" for f in s.get("fx", [])):
        cek(bv.get("aktif") or k == "video_frame", f"{di}: FX_FRAME_FLOAT butuh bingkai_video")
    if s.get("clearance", 40) < 40: w.append(f"{di}: clearance < 40 px")
    for item in lap.get("karakter_25d", []):
        for key, val in item.get("params", {}).items():
            cek(isinstance(val, (str, int, float, bool)), f"{di}.{item['id']}.{key}: parameter harus skalar")
        if folder is not None:
            nama = item["id"].split(":", 1)[1]
            aset = Path(__file__).resolve().parent.parent / "assets"
            calon = [Path(folder) / f"{nama}.svg", aset / "svg-kit" / f"{nama}.svg", aset / "icons" / f"{nama}.svg"]
            berkas = next((c for c in calon if c.is_file()), None)
            if berkas is None and not aset.is_dir():   # validator di skill: aset engine tidak tersedia
                w.append(f"{di}: karakter_25d '{item['id']}' tidak bisa diverifikasi di luar engine")
                continue
            cek(berkas is not None, f"{di}: karakter_25d '{item['id']}' tidak ditemukan (taruh {nama}.svg di folder proyek)")
            if berkas is not None and berkas.parent == Path(folder):
                for x in _svg_errors(berkas.read_text(encoding="utf-8", errors="replace")): cek(False, f"{di}.{item['id']}: {x}")
    if adalah_56(p):
        baris = list(s.get("teks", [])) + [m.get("params", {}).get("text", "") for m in semua_mg(s)
                                           if m["id"] in ("MG_KINETIC_TITLE", "MG_WORD_STAGGER", "MG_MASK_REVEAL", "MG_SUBJECT_CALLOUT", "MG_CAPTION_STRIP")]
        if any(len(str(x).split()) > 6 for x in baris):
            w.append(f"{di}: teks kinetik maksimal 6 kata per baris; ringkas, jangan menyalin subtitle")
        teks = s.get("judul") or s.get("teks") or [m for m in semua_mg(s) if m["id"] not in MG_TEKS_DEPAN]
        if teks and k not in PENUH and not (s.get("zona_teks") or lap.get("zona_teks")):
            w.append(f"{di}: isi zona_teks agar koordinat teks eksplisit (jangan andalkan default engine)")


def validasi(p, folder=None):
    e=skema.periksa(p); w=[]
    if e: return e,w
    # 5.4 adalah kontrak dasar; 5.6 ekstensi aditif; dokumen v3/v4 tanpa field version tetap diterima.
    release=p.get("version")
    if release is not None and release not in ("5.2","5.3","5.4","5.6"):
        return [f"version harus '5.2'/'5.3'/'5.4'/'5.6' (diterima: {release!r})"], w
    def cek(ok,msg):
        if not ok: e.append(msg)
    def kata(teks,maks,label): cek(0 < len(str(teks).split()) <= maks, f"{label}: teks harus 1-{maks} kata")
    mati=p["humor_mode"]=="mati"
    cek(not (p["pilar"].strip().lower() in ("kemanusiaan","duka") and not mati),"pilar Kemanusiaan/Duka wajib humor_mode=mati")
    for k,v in p.get("tema_override",{}).items():
        cek(k in KUNCI_TEMA+("font",),f"tema_override: kunci tidak dikenal '{k}'")
        cek(not re.search(r"[;{}<>]|url\s*\(",str(v)),f"tema_override.{k}: nilai tidak diizinkan")
    mat=p.get("matting",{})
    if mat:
        cek(isinstance(mat,dict),"matting harus objek")
        if mat.get("enabled"):
            cek(mat.get("engine","auto") in ("auto","modnet","rembg","u2netp","mediapipe","rvm","tanpa"),"matting.engine tidak dikenal")
            cek(mat.get("model","u2netp")=="u2netp","matting.model saat ini hanya u2netp")
            cek(320<=int(mat.get("max_width",576))<=768,"matting.max_width harus 320-768 untuk mode laptop ringan")
            cek(1<=int(mat.get("sample_every",5))<=8,"matting.sample_every harus 1-8")
    cek(p.get("particles","ambient-dust") in PARTIKEL,"particles preset tidak dikenal")
    potong,akhir,dur=p.get("potong",[]),0,p["durasi"]
    for a,b in potong:
        cek(akhir<=a<b<=dur,f"potong [{a},{b}]: harus urut, tidak tumpang tindih, dalam durasi"); akhir=b
    ids=[s["id"] for s in p["adegan"]]; cek(len(ids)==len(set(ids)),"adegan: id ganda")
    akhir,lalu=0,None
    for s in sorted(p["adegan"],key=lambda z:z["mulai"]):
        di,a,b,k=f"adegan {s['id']}",s["mulai"],s["selesai"],s["komposisi"]
        cek(0<=a<b<=dur,f"{di}: waktu di luar durasi")
        cek(0.5<=round(b-a,3)<=15,f"{di}: panjang adegan harus 0.5-15 detik")
        cek(a>=akhir-1e-6,f"{di}: bertumpuk dengan adegan sebelumnya")
        cek(all(b<=x or a>=y for x,y in potong),f"{di}: menabrak bagian yang dipotong")
        akhir=b
        _cek_56(p,s,folder,cek,w,di)
        mode=s.get("mode_visual", {"split_screen":"C","diorama_25d":"B","paper_collage":"B","kinetic_typo":"B"}.get(k,"A"))
        cek(mode in ("A","B","C"),f"{di}: mode_visual harus A/B/C")
        if mode=="A" and k in PENUH: w.append(f"{di}: komposisi ilustratif pada Mode A; pastikan wajah pembicara tetap punya ruang")
        particles=s.get("particles",p.get("particles","ambient-dust"))
        cek(particles in PARTIKEL,f"{di}: particles preset tidak dikenal")
        density=s.get("particle_density",.48)
        cek(isinstance(density,(int,float)) and 0<=density<=.72,f"{di}: particle_density harus 0-0.72")
        if b-a>6 and k!="aroll": w.append(f"{di}: {b-a:.1f} dtk; pertimbangkan variasi visual/pecah adegan")
        if k==lalu and k!="aroll": w.append(f"{di}: komposisi '{k}' sama dengan adegan sebelumnya")
        lalu=k
        isi=[x for x in ("judul","teks","data","ui","custom_visual","custom_svg","gambar","ikon","latar","mg","bingkai_video") if s.get(x)]
        lap=s.get("lapisan") or {}
        isi+=[x for x in ("mg_belakang","mg_depan","karakter_25d") if lap.get(x)]
        cek(k in ("aroll","video_frame") or bool(isi),f"{di}: komposisi {k} belum punya isi")
        if s.get("judul"): kata(s["judul"],9,di+" judul")
        if k in ("depth_sandwich","kinetic_typo"):
            cek(bool(s.get("teks") or s.get("judul") or s.get("custom_visual") or s.get("custom_svg")),f"{di}: butuh teks atau visual")
            for x in s.get("teks",[]): kata(x,3 if k=="depth_sandwich" else 5,di+" teks")
            cek(k!="depth_sandwich" or len(s.get("teks",[]))<=3,f"{di}: depth_sandwich maksimal 3 baris teks")
        if d:=s.get("data"):
            cek(bool(d.get("sumber","").strip()),f"{di}: data wajib punya sumber (angka tidak boleh dikarang)")
            cek(d["jenis"]!="donat" or 0<=d["items"][0]["nilai"]<=100,f"{di}: donat butuh nilai 0-100")
            cek(all(x["nilai"]>=0 for x in d["items"]),f"{di}: nilai data tidak boleh negatif")
        if u:=s.get("ui"): cek(bool(u.get("pesan")),f"{di}: ui.pesan kosong")
        cv=s.get("custom_visual")
        if cv:
            e.extend([f"{di}.custom_visual: {x}" for x in _svg_errors(cv["svg"])])
            e.extend(_gsap_errors(cv.get("gsap",[]),di+".custom_visual.gsap"))
        if s.get("custom_svg"):
            e.extend([f"{di}.custom_svg: {x}" for x in _svg_errors(s["custom_svg"])])
            e.extend(_gsap_errors(s.get("custom_gsap",[]),di+".custom_gsap"))
        if g:=s.get("gambar"):
            cek(folder is None or (Path(folder)/g).is_file(),f"{di}: gambar '{g}' tidak ada di folder proyek")
        for fx in s.get("fx",[]):
            cek(fx["id"] in FX_IDS,f"{di}: FX tidak dikenal {fx['id']}")
            params=fx.get("params",{})
            for key,val in params.items():
                cek(isinstance(val,(str,int,float,bool)),f"{di}.{fx['id']}.{key}: parameter harus skalar")
                if isinstance(val,(int,float)): cek(math.isfinite(val),f"{di}.{fx['id']}.{key}: angka tidak sah")
            if fx["id"]=="FX_BG_DEPTH": cek(k=="depth_sandwich",f"{di}: FX_BG_DEPTH hanya mendukung depth_sandwich")
        for mg in semua_mg(s):
            cek(mg["id"] in MG_IDS,f"{di}: MG tidak dikenal {mg['id']}")
            for key,val in mg.get("params",{}).items():
                if mg["id"]=="MG_PHONE_MOCKUP" and key=="messages":
                    cek(isinstance(val,list) and 1<=len(val)<=3 and all(isinstance(x,str) and len(x)<=72 for x in val),f"{di}.MG_PHONE_MOCKUP.messages: daftar maksimal 3 teks")
                elif (mg["id"],key) in MG_DAFTAR and isinstance(val,list):
                    cek(1<=len(val)<=6 and all(isinstance(x,str) and len(x)<=72 for x in val),f"{di}.{mg['id']}.{key}: daftar 1-6 teks, maksimal 72 karakter")
                else:
                    cek(isinstance(val,(str,int,float,bool)),f"{di}.{mg['id']}.{key}: parameter harus skalar")
        for item in s.get("sfx",[]):
            cek(isinstance(item,dict) and re.fullmatch(r"[a-z0-9_-]{2,48}",str(item.get("name",""))),f"{di}: sfx harus objek dengan name yang valid")
            if isinstance(item,dict) and item.get("name") not in SFX_IDS: w.append(f"{di}: sfx '{item.get('name')}' tidak ada di katalog; akan dilewati saat mix")
            if isinstance(item,dict):
                cek(0<=float(item.get("at",0))<=b-a,f"{di}: sfx.at di luar durasi adegan")
                cek(0<=float(item.get("volume",.7))<=1.5,f"{di}: sfx.volume harus 0-1.5")
        if mati and s.get("transisi")=="zoom_blur": w.append(f"{di}: zoom_blur terlalu energik untuk humor_mode=mati")
        cek(not (mati and (s.get("transisi")=="whip" or any(x["id"]=="FX_WHIP_PAN" for x in s.get("fx",[])))),f"{di}: whip tidak digunakan saat humor_mode=mati")
        cek(not (mati and s.get("zoom",1)>1.08),f"{di}: zoom maksimal 1.08 saat humor_mode=mati")
    if t:=p.get("thumb"):
        cek(t["detik"]<=dur,"thumb.detik di luar durasi"); kata(t["teks"],5,"thumb")
    if m:=p.get("musik"): cek(folder is None or (Path(folder)/m).is_file(),f"musik '{m}' tidak ada di folder proyek")
    return e,w


def muat_valid(jalur,folder=None,cetak=True):
    p=baca(jalur); e,w=validasi(p,folder)
    if cetak:
        for x in w: print("PERINGATAN:",x)
    if e: raise SystemExit("scene_plan tidak valid:\n- "+"\n- ".join(e))
    return p


def arsipkan_custom_visual(plan, folder):
    """Arsipkan seluruh SVG custom_visual sebagai reusable asset tanpa overwrite."""
    import hashlib
    kit=Path(__file__).resolve().parent.parent/"assets"/"svg-kit"
    kit.mkdir(parents=True,exist_ok=True)
    saved=[]
    for scene in plan.get("adegan",[]):
        cv=scene.get("custom_visual")
        if not cv: continue
        fallback=f"{plan['slug']}-s{int(scene['id']):02d}"
        base=cv.get("save_as") or fallback
        base=re.sub(r"[^a-z0-9_-]","-",base.lower()).strip("-_") or "custom-visual"
        base=base[:48]
        wanted=cv["svg"].strip()+"\n"
        digest=hashlib.sha1(wanted.encode("utf-8")).hexdigest()[:8]
        target=kit/f"{base}.svg"
        if target.exists() and target.read_text(encoding="utf-8")==wanted:
            saved.append(target.name); continue
        if target.exists(): target=kit/f"{base}-{digest}.svg"
        counter=2
        while target.exists() and target.read_text(encoding="utf-8")!=wanted:
            target=kit/f"{base}-{digest}-{counter}.svg"; counter+=1
        if not target.exists(): target.write_text(wanted,encoding="utf-8")
        saved.append(target.name)
    return saved
