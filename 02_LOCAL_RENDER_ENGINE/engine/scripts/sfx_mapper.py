"""Scene SFX map: output time -> original/generated sound, volume, pitch."""
import random
import rencana as R

def peta(plan):
    if plan.get('humor_mode')=='mati' and not plan.get('izinkan_sfx_suasana',True): return []
    rng=random.Random(plan.get('benih',7)); cuts=R.bulatkan(plan.get('potong',[])); out=[]
    def add(t,name,vol=1.0,pitch=None):
        if pitch is None:pitch=rng.uniform(.96,1.04)
        out.append((R.geser(float(t),cuts),str(name),float(vol),float(pitch)))
    for s in sorted(plan.get('adegan',[]),key=lambda x:x['mulai']):
        a,dur,k,tr=s['mulai'],s['selesai']-s['mulai'],s['komposisi'],s.get('transisi','potong')
        if plan.get('version')=='5.6' and 'sfx' in s:   # nilai eksplisit Claude menggantikan SFX otomatis
            for item in s['sfx']:
                if isinstance(item,dict):add(a+float(item.get('at',0)),item.get('name','pop_card'),item.get('volume',.7),item.get('pitch',1.0))
            continue
        if tr=='whip' or any(f.get('id')=='FX_WHIP_PAN' for f in s.get('fx',[])):add(a,'whoosh_soft',.62)
        elif tr=='wipe':add(a,'paper_tear' if k=='paper_collage' else 'whoosh_soft',.58)
        elif tr=='pudar':add(a,'shimmer',.35)
        elif tr=='zoom_blur':add(a,'whoosh_deep',.62)
        elif tr=='morph':add(a,'whoosh_deep',.42)
        elif tr=='liquid':add(a,'whoosh_soft',.45)
        elif tr=='slide_up':add(max(0,a-.55),'riser_soft',.45)
        elif tr=='dissolve_soft':add(a,'chime_rise',.3)
        if k=='floating_card':add(a+.1,'pop_card',.7)
        elif k=='depth_sandwich':add(a+.08,'impact_low',.55)
        if any(w in ('hikmah','nasihat','renungan','akhlak','syukur') for w in str(s.get('judul','')).lower().split()):add(a+.42,'wisdom_chime',.32)
        if k=='paper_collage' and tr!='wipe':add(a,'paper_tear',.65)
        if k=='kinetic_typo':
            words=s.get('teks') or str(s.get('judul','')).split();step=min(.55,max(.16,(dur-.7)/max(1,len(words))))
            for i in range(len(words)):add(a+.05+i*step,'type_click',.55)
        if s.get('data'):
            for i in range(min(8,len(s['data'].get('items',[]))*2+2)):add(a+.35+i*.12,'counter_tick',.45)
        for item in s.get('sfx',[]):
            if isinstance(item,dict):add(a+float(item.get('at',0)),item.get('name','pop_card'),item.get('volume',.7),item.get('pitch',1.0))
    return sorted((x for x in out if x[0]>=0),key=lambda x:x[0])
