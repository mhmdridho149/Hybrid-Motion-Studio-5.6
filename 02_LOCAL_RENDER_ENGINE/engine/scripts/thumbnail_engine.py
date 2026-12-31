"""Layered smart thumbnail (1280x720) with optional rembg cutout and safe typography."""
from pathlib import Path
import subprocess,cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import background_engine,matte_engine
import rencana as R
AS=Path(__file__).resolve().parent.parent/'assets'
def frame(video,sec):
    cmd=['ffmpeg','-v','error','-ss',str(max(0,float(sec))),'-i',str(video),'-frames:v','1','-vf','scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720','-f','image2pipe','-vcodec','mjpeg','-']
    p=subprocess.run(cmd,capture_output=True,check=True); a=np.frombuffer(p.stdout,np.uint8); im=cv2.imdecode(a,cv2.IMREAD_COLOR)
    if im is None:raise RuntimeError('Tidak bisa mengambil frame thumbnail')
    return im

def frame_tegak(video,sec):
    cmd=['ffmpeg','-v','error','-ss',str(max(0,float(sec))),'-i',str(video),'-frames:v','1','-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920','-f','rawvideo','-pix_fmt','bgr24','-']
    p=subprocess.run(cmd,capture_output=True,check=True)
    if len(p.stdout)<1080*1920*3:raise RuntimeError('Tidak bisa mengambil frame thumbnail')
    return np.frombuffer(p.stdout[:1080*1920*3],np.uint8).reshape(1920,1080,3).copy()

def pas_teks(draw,teks,lebar,tinggi,maks=112):
    """Ukuran font terbesar yang muat di kolom (maks 4 baris)."""
    for ukuran in range(maks,35,-4):
        font=ImageFont.truetype(str(AS/'fonts'/'Inter-ExtraBold.otf'),ukuran)
        baris=[];kini=''
        for kata in teks.split():
            coba=(kini+' '+kata).strip()
            if kini and draw.textbbox((0,0),coba,font=font,stroke_width=4)[2]>lebar:baris.append(kini);kini=kata
            else:kini=coba
        baris.append(kini)
        if len(baris)<=4 and len(baris)*ukuran*1.14<=tinggi and all(draw.textbbox((0,0),b,font=font,stroke_width=4)[2]<=lebar for b in baris):break
    return font,baris,ukuran

def berlapis(video,plan,second,varian):
    """Varian 5.6: latar, subjek (cutout + rim) atau bingkai di satu sisi, teks di sisi lain tanpa tumpang tindih."""
    cfg=plan.get('thumb') or {}
    tegak=frame_tegak(video,second)
    preset={'motivasi':'uplifting','edukasi':'digital-grid','dokumenter':'dark-textured','dongeng':'warm-reflective','hening':'night-bokeh'}.get(plan.get('tema'),'dark-textured')
    kanvas=cv2.resize(background_engine.latar(preset,accent=(110,130,210),seed=plan.get('benih',7)),(1280,720))
    hexa=str(R.tema(plan)['aksen']).lstrip('#')
    aksen=tuple(int(hexa[i:i+2],16) for i in (0,2,4))
    teks_kiri=str(cfg.get('text_side','auto')).lower()!='right'
    alpha=None
    matcfg=plan.get('matting') or {}
    if varian=='berlapis' and matcfg.get('enabled',True):
        backend=matte_engine.buat(matcfg.get('engine','auto'),max_width=576,sample_every=1)
        if backend:
            a=backend.alpha(tegak)
            if 0.03<=(a>127).mean()<=0.90:alpha=a
    if alpha is not None:
        x,y,w,h=cv2.boundingRect((alpha>127).astype(np.uint8))
        skala=min(600/w,900/h)
        sub=cv2.resize(tegak[y:y+h,x:x+w],None,fx=skala,fy=skala,interpolation=cv2.INTER_AREA)
        am=cv2.resize(alpha[y:y+h,x:x+w],(sub.shape[1],sub.shape[0]),interpolation=cv2.INTER_AREA)
        sh,sw=am.shape
        cx=950 if teks_kiri else 330
        ox,oy=int(cx-sw/2),max(40,720-sh)
        layer=np.zeros_like(kanvas);alas=np.zeros(kanvas.shape[:2],np.uint8)
        th,tw=min(sh,720-oy),min(sw,1280-ox)
        layer[oy:oy+th,ox:ox+tw]=sub[:th,:tw];alas[oy:oy+th,ox:ox+tw]=am[:th,:tw]
        rim=cv2.subtract(cv2.GaussianBlur(cv2.dilate(alas,np.ones((15,15),np.uint8)),(0,0),7),alas)
        kanvas=kanvas.astype(np.float32)
        kanvas+=np.array(aksen[::-1],np.float32)*(rim.astype(np.float32)/255)[:,:,None]
        m=(alas.astype(np.float32)/255)[:,:,None]
        kanvas=np.clip(layer*m+np.clip(kanvas,0,255)*(1-m),0,255).astype(np.uint8)
        batas=(ox,ox+tw)
    else:
        bw,bh=500,624
        ox,oy=(720 if teks_kiri else 60),48
        fy=float(next((s.get('fokus_y') for s in plan['adegan'] if s.get('fokus_y')),0.40))
        cw,ch=1080,int(1080*bh/bw)
        y0=int(min(1920-ch,max(0,fy*1920-ch*.48)))
        isi=cv2.resize(tegak[y0:y0+ch],(bw,bh),interpolation=cv2.INTER_AREA)
        mk=Image.new('L',(bw,bh),0);ImageDraw.Draw(mk).rounded_rectangle((0,0,bw-1,bh-1),36,fill=255)
        m=(np.asarray(mk,np.float32)/255)[:,:,None]
        roi=kanvas[oy:oy+bh,ox:ox+bw]
        kanvas[oy:oy+bh,ox:ox+bw]=np.clip(isi*m+roi*(1-m),0,255).astype(np.uint8)
        batas=(ox,ox+bw)
    im=Image.fromarray(cv2.cvtColor(kanvas,cv2.COLOR_BGR2RGB)).convert('RGBA')
    d=ImageDraw.Draw(im,'RGBA')
    if alpha is None:d.rounded_rectangle((batas[0],oy,batas[1]-1,oy+bh-1),36,outline=aksen+(255,),width=7)
    kiri,kanan=(64,batas[0]-40) if teks_kiri else (batas[1]+40,1216)
    title=(cfg.get('teks') or next((s.get('judul') for s in plan.get('adegan',[]) if s.get('judul')),'Pesan Utama')).upper()
    font,baris,ukuran=pas_teks(d,title,kanan-kiri,500)
    y=max(60,int((640-len(baris)*ukuran*1.14)//2))
    for b in baris:
        d.text((kiri,y),b,font=font,fill=(255,249,238,255),stroke_width=4,stroke_fill=(10,12,22,230))
        y+=int(ukuran*1.14)
    label=str(plan.get('pilar','REFLEKSI')).upper()[:24]
    kecil=ImageFont.truetype(str(AS/'fonts'/'Inter-SemiBold.otf'),26)
    lebar=d.textbbox((0,0),label,font=kecil)[2]
    d.rounded_rectangle((kiri,628,kiri+lebar+44,680),radius=18,fill=(255,180,65,240))
    d.text((kiri+22,638),label,font=kecil,fill=(20,18,24,255))
    return im

def create(video,plan,folder,out_dir,second=None):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);second=float(second if second is not None else (plan.get('thumb') or {}).get('detik',1))
    varian=(plan.get('thumb') or {}).get('varian','klasik')
    if varian in ('berlapis','bingkai'):
        path=out_dir/'thumbnail.jpg';berlapis(video,plan,second,varian).convert('RGB').save(path,quality=93,optimize=True)
        return path
    base=frame(video,second); h,w=base.shape[:2]
    preset={'motivasi':'uplifting','edukasi':'digital-grid','dokumenter':'dark-textured','dongeng':'warm-reflective','hening':'night-bokeh'}.get(plan.get('tema'),'dark-textured')
    far=background_engine.latar(preset,accent=(110,130,210),seed=plan.get('benih',7));far=cv2.resize(far,(w,h))
    backend=matte_engine.buat('rembg',max_width=576,sample_every=1) if plan.get('matting',{}).get('enabled') else None
    alpha=backend.alpha(base) if backend else None
    if alpha is not None:
        alpha=cv2.resize(alpha,(w,h));sub=base.copy()
        # Rim is a narrow outer ring, not a blurred opaque copy of the subject.
        dil=cv2.dilate(alpha,np.ones((9,9),np.uint8),iterations=1)
        blur=cv2.GaussianBlur(dil,(0,0),5)
        rim=np.clip(blur.astype(np.int16)-alpha.astype(np.int16),0,90).astype(np.uint8)
        glow=np.zeros_like(far);glow[:]=[176,170,255]
        glow_layer=cv2.multiply(glow,cv2.merge([rim]*3),scale=1/255)
        far=cv2.add(far,cv2.GaussianBlur(glow_layer,(0,0),3))
        # Subtle sharpening after low-resolution matting.
        soft=cv2.GaussianBlur(sub,(0,0),1.0);sub=cv2.addWeighted(sub,1.10,soft,-.10,0)
        m=(alpha.astype(np.float32)/255)[:,:,None]
        composed=np.clip(sub*m+far*(1-m),0,255).astype(np.uint8)
    else:composed=cv2.addWeighted(far,.58,base,.42,0)
    im=Image.fromarray(cv2.cvtColor(composed,cv2.COLOR_BGR2RGB)).convert('RGBA')
    d=ImageDraw.Draw(im,'RGBA')
    try:font=ImageFont.truetype(str(AS/'fonts'/'Inter-ExtraBold.otf'),56)
    except Exception:font=ImageFont.load_default()
    thumb_cfg=plan.get('thumb') or {}
    title=(thumb_cfg.get('teks') or next((s.get('judul') for s in plan.get('adegan',[]) if s.get('judul')),'Pesan Utama')).upper()
    layout=str(thumb_cfg.get('layout','left')).lower()
    requested_side=str(thumb_cfg.get('text_side','auto')).lower()
    explicit_side=requested_side in ('left','right')
    centered_layout=layout in ('center','bottom') and not explicit_side
    max_text_width=1080 if centered_layout else 690
    words=title.split();lines=[];line=''
    for word in words:
        test=(line+' '+word).strip()
        if d.textbbox((0,0),test,font=font,stroke_width=2)[2]>max_text_width and line:lines.append(line);line=word
        else:line=test
    if line:lines.append(line)
    # Explicit text_side wins. Legacy layout='left' keeps its original placement;
    # center/bottom layout uses centered typography unless the user sets a side.
    if requested_side=='left' or (not explicit_side and layout=='left'):
        text_left=True
    elif requested_side=='right':
        text_left=False
    elif centered_layout:
        text_left=None
    else:
        text_left=True
        try:
            cascade=cv2.CascadeClassifier(str(Path(cv2.data.haarcascades)/'haarcascade_frontalface_default.xml'))
            faces=cascade.detectMultiScale(cv2.cvtColor(base,cv2.COLOR_BGR2GRAY),scaleFactor=1.12,minNeighbors=5,minSize=(48,48))
            if len(faces):
                fx,fy,fw,fh=max(faces,key=lambda q:q[2]*q[3]);text_left=(fx+fw/2)>w/2
        except Exception:pass
    if centered_layout:
        y=max(470,600-len(lines)*70) if layout=='bottom' else max(54,(720-len(lines)*70)//2)
        shade=Image.new('RGBA',im.size,(0,0,0,0));sd=ImageDraw.Draw(shade)
        rect=(0,470,w,720) if layout=='bottom' else (0,0,w,720)
        sd.rectangle(rect,fill=(4,8,18,48));shade=shade.filter(ImageFilter.GaussianBlur(55));im=Image.alpha_composite(im,shade);d=ImageDraw.Draw(im,'RGBA')
        for text_line in lines[:3]:
            line_width=d.textbbox((0,0),text_line,font=font,stroke_width=2)[2]
            d.text(((w-line_width)//2,y),text_line,font=font,fill=(255,249,238,255),stroke_width=4,stroke_fill=(10,12,22,220))
            y+=68
    else:
        x=54 if text_left else w-54-max_text_width
        y=max(54,(720-len(lines)*70)//2)
        shade=Image.new('RGBA',im.size,(0,0,0,0));sd=ImageDraw.Draw(shade)
        rect=(0,0,760,720) if text_left else (w-760,0,w,720)
        sd.rectangle(rect,fill=(4,8,18,55));shade=shade.filter(ImageFilter.GaussianBlur(55));im=Image.alpha_composite(im,shade);d=ImageDraw.Draw(im,'RGBA')
        for text_line in lines[:3]:
            d.text((x,y),text_line,font=font,fill=(255,249,238,255),stroke_width=4,stroke_fill=(10,12,22,220))
            y+=68
    d.rounded_rectangle((54,620,420,674),radius=18,fill=(255,180,65,235))
    d.text((76,628),str(plan.get('pilar','REFLEKSI')).upper()[:24],font=ImageFont.truetype(str(AS/'fonts'/'Inter-SemiBold.otf'),22),fill=(20,18,24,255))
    path=out_dir/'thumbnail.jpg';im.convert('RGB').save(path,quality=93,optimize=True)
    return path
