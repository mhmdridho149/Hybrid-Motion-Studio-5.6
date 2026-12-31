"""Auto-director 5.6: FALLBACK saja. Hanya mengisi field yang benar-benar kosong.

Nilai eksplisit di scene_plan.json (ditulis Claude) adalah kebenaran dan tidak pernah
ditimpa. Default tata letak 5.6 hanya diisi untuk plan `version: "5.6"`, sehingga
rencana 5.4 dirender seperti sebelumnya.
"""
from __future__ import annotations
import rencana as R

MODES={"aroll":"A","floating_card":"A","depth_sandwich":"A","split_screen":"C","diorama_25d":"B","paper_collage":"B","kinetic_typo":"B","video_frame":"A"}
PRESETS={"ambient-dust","digital-pulse","bokeh-night","rain-mist","rising-sparks","sakura-petals","starfield","ember-glow","tech-grid","snow-soft"}

KEYWORDS={
 "rain-mist":("duka","haru","sedih","kehilangan","rindu","hujan","empati","berat hati"),
 "bokeh-night":("malam","sunyi","hening","kontemplasi","renungan","sepertiga malam","tidur"),
 "digital-pulse":("digital","teknologi","ponsel","media sosial","internet","notifikasi","aplikasi","data"),
 "rising-sparks":("semangat","motivasi","berani","bangkit","usaha","tekad","aksi","mulai"),
 "ambient-dust":("syukur","sabar","hikmah","nasihat","refleksi","tenang","ikhlas","akhlak"),
 "sakura-petals":("bunga","musim","lembut","harapan","baru","tumbuh"),
 "starfield":("semesta","bintang","luas","renungan","takdir"),
 "ember-glow":("bara","tekad","perjuangan","hangat","bangkit"),
 "tech-grid":("sistem","jaringan","kode","struktur","masa depan"),
 "snow-soft":("salju","dingin","sunyi","bersih","tenang")
}

TEKS_ANIM={"kinetic_typo":{"gaya":"stagger","masuk":"pop"},"depth_sandwich":{"gaya":"stagger","masuk":"naik"}}

def infer_particle(plan,scene):
    if scene.get("particles") in PRESETS:return scene["particles"]
    text=" ".join(str(x) for x in [plan.get("pilar", ""),plan.get("tema", ""),scene.get("judul", "")," ".join(scene.get("teks",[]))]).lower()
    for preset,words in KEYWORDS.items():
        if any(w in text for w in words):return preset
    return {"edukasi":"digital-pulse","dokumenter":"bokeh-night","dongeng":"ambient-dust","promo":"digital-pulse","hening":"bokeh-night","motivasi":"rising-sparks"}.get(plan.get("tema"),"ambient-dust")

def _isi_56(s):
    """Lengkapi default 5.6 per komposisi. setdefault saja: tidak ada nilai yang diganti."""
    k=s.get("komposisi")
    sub=dict(s.get("subjek") or {}); sub.setdefault("aktif",False); s["subjek"]=sub
    if k=="video_frame":
        bv=dict(s.get("bingkai_video") or {})
        bv.setdefault("aktif",True); bv.setdefault("sumber","asli"); bv.setdefault("rect",[dict(R.BINGKAI_BAWAAN)])
        s["bingkai_video"]=bv
    lap=dict(s.get("lapisan") or {})
    if "mode_video" not in lap:
        butuh=R.perlu_cutout(s) or bool(lap.get("mg_belakang")) or (bool(lap.get("latar_gerak")) and s["mode_visual"]=="A" and not R.bingkai_aktif(s))
        lap["mode_video"]="cutout" if butuh else "asli"
    s["lapisan"]=lap
    teks=dict(s.get("teks_anim") or {})
    for key,val in TEKS_ANIM.get(k,{"gaya":"reveal","masuk":"naik"}).items(): teks.setdefault(key,val)
    teks.setdefault("per_kata",True)
    s["teks_anim"]=teks

def apply(plan):
    """Mutates an in-memory plan only; never writes back to the user's scene_plan.json."""
    p=dict(plan); scenes=[]
    for src in p.get("adegan",[]):
        s=dict(src)
        s.setdefault("mode_visual",MODES.get(s.get("komposisi"),"A"))
        s.setdefault("particles",infer_particle(p,s))
        s.setdefault("particle_density",0.42 if s["particles"] in ("bokeh-night","rain-mist") else 0.48)
        s["particle_density"]=max(0.0,min(.72,float(s["particle_density"])))
        if R.adalah_56(p) or s.get("komposisi")=="video_frame": _isi_56(s)
        scenes.append(s)
    p["adegan"]=scenes
    p.setdefault("matting",{"enabled":True,"engine":"modnet","model":"u2netp","max_width":576,"sample_every":5,"background":"dark-textured","edge_feather":1.2})
    p.setdefault("particles","ambient-dust")
    return p
