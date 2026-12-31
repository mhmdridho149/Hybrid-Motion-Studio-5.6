#!/usr/bin/env python3
"""Local renderer: HTML/GSAP stage -> frame compositing -> FFmpeg MP4."""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
import cv2
import konfig, rencana as R, srt_to_ass, audio_engine, matte_engine, web_renderer, voice_marker, visual_director

ASET = Path(__file__).resolve().parent.parent / "assets"


def cari(folder, *pola):
    for pattern in pola:
        found=sorted(Path(folder).glob(pattern))
        if found: return found[0]
    return None


def _sumber_media(folder, slug):
    """Auto-discovery v5.4: pilih video sumber dan SRT tanpa nama baku."""
    import media_discovery
    found = media_discovery.discover(folder)
    ready = folder / f"{slug}_siap.mp4"
    video = ready if ready.is_file() else folder / found["video"]
    srt = (folder / found["transcript"]) if found.get("transcript") else None
    return video, srt


def pilih_encoder(crf, preset="fast", preview=False):
    if preview: return ["-c:v","libx264","-preset","ultrafast","-crf","27","-threads","2"]
    nv=["-c:v","h264_nvenc","-preset","p5","-rc","vbr","-cq",str(crf+1),"-b:v","0"]
    try:
        test=subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=s=320x180:d=0.1",*nv,"-f","null","-"],capture_output=True,timeout=30)
        if test.returncode==0: return nv
    except Exception: pass
    return ["-c:v","libx264","-preset",preset,"-crf",str(crf),"-threads","2"]


def periksa_zona(plan, folder):
    pang,temuan=web_renderer.Panggung(web_renderer.siapkan(plan),folder),[]
    try:
        for scene in plan["adegan"]:
            t=scene["mulai"]+(scene["selesai"]-scene["mulai"])*.75
            pang.page.evaluate("t => render(t)",t)
            if R.pakai_tata(plan,scene):
                # tanpa matte di sini: depth_sandwich tetap dianggap di belakang bila matting aktif
                di_belakang=(plan.get("matting") or {}).get("enabled") and scene["komposisi"]=="depth_sandwich"
                for pesan in web_renderer.tata_adegan(pang.page,scene,None,termasuk_belakang=not di_belakang):
                    print(f"tata adegan {scene['id']} (perkiraan tanpa matte): {pesan}")
                pang.page.evaluate("t => render(t)",t)
            temuan += [f"adegan {scene['id']}: {item}" for item in pang.page.evaluate("periksaZona()")]
        pang.cek_galat()
    finally: pang.tutup()
    for item in temuan: print("PERINGATAN zona aman:",item)
    return temuan


def tulis_laporan(folder, plan, matte, laporan):
    """Catatan faktual penyesuaian kompositor (bukan keputusan desain baru)."""
    if not any(R.pakai_tata(plan,s) for s in plan["adegan"]):
        return
    isi={"versi":1,"matting":matte.nama if matte else "tidak aktif","penyesuaian":laporan}
    (Path(folder)/"LAPORAN_KOMPOSISI.json").write_text(json.dumps(isi,ensure_ascii=False,indent=2),encoding="utf-8")
    for item in laporan: print("komposisi:",item)


def render(folder, keluar=None, mode_matte="auto", pratinjau=None, cek=False, preview_video=False):
    folder=Path(folder).resolve()
    plan=R.muat_valid(folder/"scene_plan.json",folder)
    plan=visual_director.apply(plan)
    slug=plan["slug"]
    video, srt = _sumber_media(folder, slug)
    marker_result = None
    if srt:
        try:
            plan, srt, marker_result = voice_marker.analyze_and_apply(folder, srt, plan)
        except ValueError as exc:
            raise SystemExit(str(exc))
    if cek:
        print(f"scene_plan valid: {len(plan['adegan'])} adegan, tema {plan['tema']}")
        print("video:",video.name if video else "BELUM ADA","| subtitle:",srt.name if srt else "BELUM ADA")
        temuan=periksa_zona(plan,folder)
        if not temuan: print("zona aman: OK")
        return None
    if not video: raise SystemExit(f"Video tidak ada: {slug}_siap.mp4. Jalankan 1_siapkan.bat dahulu.")
    prof=konfig.muat(folder)
    meta=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(video)],capture_output=True,text=True,check=True)
    if abs(float(meta.stdout)-plan["durasi"])>(1.5/R.FPS):
        raise SystemExit(f"Durasi video {float(meta.stdout):.3f} detik berbeda dari scene_plan {plan['durasi']:.3f} lebih dari 1,5 frame. Jangan izinkan frame akhir diduplikasi/terlewat; periksa timebase.")
    need_matte=any(R.perlu_cutout(s) for s in plan["adegan"])
    matcfg=plan.get("matting", {})
    # pratinjau video plan 5.6 yang bergantung cutout harus memakai matte agar mewakili hasil akhir
    wakili=any(R.perlu_cutout(s) and R.pakai_tata(plan,s) for s in plan["adegan"])
    want_matte=bool(matcfg.get("enabled",False)) and (not preview_video or wakili)
    mesin=mode_matte if mode_matte!="auto" else matcfg.get("engine","auto")   # --matte di CLI menang
    matte=matte_engine.buat(mesin,max_width=matcfg.get("max_width",576),sample_every=matcfg.get("sample_every",5),edge_feather=matcfg.get("edge_feather",1.2)) if want_matte else None
    kata=voice_marker._extract_words_json(Path(srt).with_suffix(".words.json")) if srt else None
    laporan=[]
    bahan={"kata":kata,"laporan":laporan,"ada_subtitle":bool(srt)}
    if need_matte or matcfg.get("enabled"):
        print("matting:",matte.nama if matte else "tidak aktif; A-roll memakai fallback tanpa cutout")
    if pratinjau is not None:
        out=folder/f"pratinjau_frame_{pratinjau:g}.png"
        for frame in web_renderer.render_bingkai(plan,folder,video,matte,ambil_detik=pratinjau,progres=lambda *_:None,**bahan):
            cv2.imencode(".png",frame)[1].tofile(str(out))
        tulis_laporan(folder,plan,matte,laporan)
        print("frame pratinjau:",out); return out
    start=time.time()
    if preview_video:
        keluar=Path(keluar or folder/f"pratinjau_{slug}.mp4").resolve()
        target_width,target_height=540,960
    else:
        keluar=Path(keluar or folder/f"hasil_{slug}.mp4").resolve()
        target_width,target_height=prof["ekspor"]["lebar"],prof["ekspor"]["lebar"]*16//9
    with tempfile.TemporaryDirectory(prefix="hms_render_") as temp:
        temp=Path(temp)
        filters=["noise=c0s=2:c0f=t"]
        if srt:
            lines=srt_to_ass.dari_berkas(srt,plan,prof,temp/"sub.ass")
            (temp/"fonts").mkdir()
            for font in (ASET/"fonts").glob("*.[ot]tf"): shutil.copy(font,temp/"fonts")
            filters.append("subtitles=sub.ass:fontsdir=fonts")
            print("subtitle:",lines,"baris dari",srt.name)
        else: print("CATATAN: file SRT belum ada; render tanpa subtitle tertanam.")
        if target_width!=R.W: filters.append(f"scale={target_width}:{target_height}")
        filters.append("format=yuv420p")
        audio_engine.campur(plan,folder,video,temp/"audio.wav",prof,temp)
        enc=pilih_encoder(prof["ekspor"]["crf"],prof["ekspor"]["preset"],preview_video)
        print("encoder:"," ".join(enc[:4]))
        output_frames=sum(int(round((b-a)*R.FPS)) for a,b in R.simpan(plan))
        if output_frames < 1:raise SystemExit("Semua frame terpotong; tidak ada durasi untuk dirender.")
        cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{R.W}x{R.H}","-r",str(R.FPS),"-i","-",
             "-i",str(temp/"audio.wav"),"-vf",",".join(filters),"-frames:v",str(output_frames),*enc,"-maxrate","14M","-bufsize","28M","-c:a","aac","-b:a","192k","-ar","48000","-shortest","-movflags","+faststart",str(temp/"hasil.tmp.mp4")]
        # Keep FFmpeg diagnostics in a file instead of an unread PIPE (avoids pipe
        # deadlocks and preserves the actual encoder error on Windows).
        ffmpeg_log = temp / "ffmpeg.stderr.log"
        proc = None
        try:
            with ffmpeg_log.open("wb") as log:
                proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                        stderr=log, cwd=temp)
                try:
                    for frame in web_renderer.render_bingkai(plan, folder, video, matte, **bahan):
                        if proc.poll() is not None:
                            raise RuntimeError("FFmpeg berhenti sebelum seluruh frame dikirim.")
                        proc.stdin.write(frame.tobytes())
                finally:
                    if proc.stdin and not proc.stdin.closed:
                        proc.stdin.close()
                code = proc.wait()
        except BaseException as exc:
            if proc is not None and isinstance(exc, OSError):   # pipa putus: FFmpeg sedang keluar
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired: pass
            mati_sendiri = proc is not None and proc.poll() not in (None, 0)
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait()
            detail = ffmpeg_log.read_text(encoding="utf-8", errors="replace").strip() if ffmpeg_log.is_file() else ""
            if detail:
                shutil.copy(ffmpeg_log, folder / "ffmpeg.stderr.log")   # folder sementara akan dihapus
            if mati_sendiri and isinstance(exc, (OSError, RuntimeError)):
                raise RuntimeError(f"FFmpeg gagal di tengah encode (exit {proc.returncode}). "
                                   + (detail[-4000:] or "Tidak ada detail dari FFmpeg.")) from exc
            raise
        if code:
            detail = ffmpeg_log.read_text(encoding="utf-8", errors="replace").strip()
            shutil.copy(ffmpeg_log, folder / "ffmpeg.stderr.log")   # folder sementara akan dihapus
            raise RuntimeError("FFmpeg gagal saat encode (exit "
                               + str(code) + "). " + (detail[-4000:] or "Tidak ada detail dari FFmpeg."))
        tmp_output = temp / "hasil.tmp.mp4"
        if not tmp_output.is_file() or tmp_output.stat().st_size < 1024:
            raise RuntimeError("FFmpeg selesai tanpa menghasilkan MP4 yang valid.")
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,size",
             "-of", "json", str(tmp_output)],
            capture_output=True, text=True, errors="replace"
        )
        if probe.returncode:
            raise RuntimeError("MP4 sementara tidak dapat dibaca FFprobe: " + probe.stderr[-2000:])
        try:
            import json
            output_meta = json.loads(probe.stdout).get("format", {})
            output_duration = float(output_meta.get("duration", 0))
        except (ValueError, TypeError):
            output_duration = 0
        expected_duration = sum(b-a for a,b in R.simpan(plan))
        if output_duration <= 0 or abs(output_duration - expected_duration) > (2.0 / R.FPS):
            raise RuntimeError(f"Durasi MP4 hasil tidak sesuai: {output_duration:.3f}s; target {expected_duration:.3f}s.")
        keluar.parent.mkdir(parents=True,exist_ok=True)
        # Replace only after FFmpeg and FFprobe both validate the temporary output.
        # salin dulu ke folder tujuan lalu ganti secara atomik
        antara = keluar.with_name(keluar.stem + ".tmp" + keluar.suffix)
        try:
            shutil.copy(tmp_output, antara)
            os.replace(antara, keluar)
        finally:
            antara.unlink(missing_ok=True)
    tulis_laporan(folder,plan,matte,laporan)
    if not preview_video:
        saved=R.arsipkan_custom_visual(plan,folder)
        if saved: print("SVG reusable diarsipkan:", ", ".join(saved))
        try:
            import thumbnail_engine
            thumb_path=thumbnail_engine.create(video,plan,folder,keluar.parent,(plan.get("thumb") or {}).get("detik",1))
            print("thumbnail:",thumb_path.name)
        except Exception as exc:
            print("PERINGATAN: generator thumbnail gagal:",exc)
    print(f"SELESAI: {keluar} ({time.time()-start:.0f} dtk)")
    return keluar


def buat_thumb(plan,folder,video,t,keluar):
    satu=dict(plan,potong=[],adegan=[{"id":1,"mulai":0,"selesai":plan["durasi"],"komposisi":"floating_card","sisi":"kiri","judul":t["teks"],"aksen":t.get("aksen","")}])
    pang=web_renderer.Panggung(satu,folder)
    try:
        pang.page.add_style_tag(content=".kartu{top:1020px;width:842px;text-align:center}.kartu .judul{font-size:112px}.garis-aksen{display:none}")
        st,_,front=pang.bingkai(1.0)
        proc=subprocess.run(["ffmpeg","-v","error","-ss",f"{t['detik']:.2f}","-i",str(video),"-frames:v","1","-vf",f"scale={R.W}:{R.H}:force_original_aspect_ratio=increase,crop={R.W}:{R.H}","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True,check=True)
        import numpy as np
        frame=np.frombuffer(proc.stdout,np.uint8).reshape(R.H,R.W,3).copy()
        for rect in st["kaca"]: web_renderer.kaca(frame,rect)
        web_renderer.tempel(frame,front)
        cv2.imencode(".png",frame)[1].tofile(str(keluar)); print("thumbnail:",keluar.name)
    finally: pang.tutup()

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("folder"); parser.add_argument("--keluar"); parser.add_argument("--matte",default="auto",choices=["auto","rvm","mediapipe","tanpa"])
    parser.add_argument("--pratinjau",type=float); parser.add_argument("--pratinjau-video",action="store_true"); parser.add_argument("--cek",action="store_true")
    args=parser.parse_args(); render(args.folder,args.keluar,args.matte,args.pratinjau,args.cek,args.pratinjau_video)
