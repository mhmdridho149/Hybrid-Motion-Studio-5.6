"""Audio mix lokal: utamakan vo_clean.wav, selaraskan dengan timebase video, lalu mix BGM/SFX."""
import json, re, subprocess, wave, math
from pathlib import Path
import numpy as np
import rencana as R
import sfx_mapper

SR = 48000
ASET = Path(__file__).resolve().parent.parent / "assets"


def pcm(jalur, filter_=None):
    cmd = ["ffmpeg", "-v", "error", "-i", str(jalur), "-vn"] + (["-af", filter_] if filter_ else []) + ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True, check=True)
    if not r.stdout:
        raise SystemExit(f"Audio kosong atau tidak terbaca: {jalur}")
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def tulis(jalur, x):
    with wave.open(str(jalur), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def normalkan(masuk, keluar, lufs, tp):
    dasar = f"loudnorm=I={lufs}:TP={tp}:LRA=11"
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(masuk), "-af", dasar + ":print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True, errors="replace", check=True)
    blocks = re.findall(r"\{[^{}]*\}", proc.stderr)
    if not blocks:
        raise SystemExit("Analisis loudness gagal; periksa berkas audio.")
    m = json.loads(blocks[-1])
    if m.get("input_i") in ("-inf", "inf"):
        raise SystemExit("Audio vokal senyap: periksa vo_clean.wav atau audio rekaman.")
    f = (f"{dasar}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
         f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(masuk), "-af", f, "-c:a", "pcm_s16le", str(keluar)], check=True)


def cari_vo(folder, slug, prof):
    """Audio enhanced dari auto-discovery v5.4 (nama bebas) atau override profil."""
    configured = prof.get("audio", {}).get("vo_clean_file", "auto")
    if configured != "auto":
        p = Path(folder) / configured
        if not p.is_file():
            raise SystemExit(f"File audio enhanced dari profil tidak ditemukan: {p}")
        return p
    import media_discovery
    # Do not swallow discovery errors: an ambiguous enhanced-audio selection must
    # stop the render, never silently fall back to the unprocessed camera track.
    found = media_discovery.discover(folder)
    if found.get("enhanced_audio"):
        return Path(folder) / found["enhanced_audio"]
    return None


def potong_dengan_offset(x, a, b, offset):
    """Ambil waktu video [a,b); offset positif berarti awal vo_clean lebih lambat dari video."""
    start = int(round((a - offset) * SR)); end = int(round((b - offset) * SR))
    count = max(0, end - start)
    out = np.zeros((count, 2), dtype=np.float32)
    src0, src1 = max(0, start), min(len(x), end)
    if src1 > src0:
        dst0 = max(0, -start)
        out[dst0:dst0 + (src1 - src0)] = x[src0:src1]
    return out


def nada(x, p):
    n = max(1, int(len(x) / p))
    return np.stack([np.interp(np.linspace(0, max(0, len(x) - 1), n), np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)



def duck_ffmpeg(bgm_path, voice_path, out_path, cfg):
    """Use FFmpeg sidechaincompress (BGM input first, VO as sidechain)."""
    threshold=float(cfg.get("sidechain_threshold",0.035))
    ratio=float(cfg.get("sidechain_ratio",7.0))
    attack=float(cfg.get("sidechain_attack_ms",35.0))
    release=float(cfg.get("sidechain_release_ms",420.0))
    makeup=float(cfg.get("sidechain_makeup",1.0))
    filt=(f"[0:a]aresample={SR}[bg];"
          f"[1:a]aresample={SR}[sc];"
          f"[bg][sc]sidechaincompress=threshold={threshold}:ratio={ratio}:attack={attack}:release={release}:makeup={makeup}:link=average[duck]")
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(bgm_path),"-i",str(voice_path),"-filter_complex",filt,"-map","[duck]","-ac","2","-ar",str(SR),"-c:a","pcm_s16le",str(out_path)]
    subprocess.run(cmd,capture_output=True,check=True)
    return pcm(out_path)


def normal_sfx(x, puncak):
    """Samakan puncak tiap SFX (penguatan maks 4x); ambien sengaja tidak dinormalkan."""
    p = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * min(4.0, puncak / p) if p > 1e-4 else x


def klip_lunak(x, batas):
    """Soft-clip: hanya bagian di atas 90% batas yang dilengkungkan."""
    lebih = np.abs(x) > batas * .9
    x[lebih] = np.sign(x[lebih]) * (batas * .9 + batas * .1 * np.tanh((np.abs(x[lebih]) - batas * .9) / (batas * .1)))
    return x


def redam_musik(sfx, kuat):
    """Envelope 0..1 dari bus SFX -> pengali BGM (1 saat hening, 1-kuat saat SFX penuh)."""
    n, blok = len(sfx), SR // 100
    env = np.array([np.max(np.abs(sfx[i:i + blok])) for i in range(0, n, blok)], np.float32)
    halus, nilai = np.empty_like(env), 0.0
    lepas = math.exp(-blok / (SR * .25))
    for j, e in enumerate(env):
        nilai = max(float(e), nilai * lepas)
        halus[j] = nilai
    halus = np.clip(halus / .2, 0, 1)
    g = np.interp(np.arange(n), np.arange(len(halus)) * blok + blok / 2, halus)
    return (1 - kuat * g)[:, None]


def campur(plan, folder, video, keluar, prof, tmp):
    tmp, a = Path(tmp), prof["audio"]
    tmp.mkdir(parents=True, exist_ok=True)
    Path(keluar).parent.mkdir(parents=True, exist_ok=True)
    vo = cari_vo(folder, plan["slug"], prof)
    sumber = vo or Path(video)
    print("Sumber vokal:", sumber.name if vo else f"audio video ({Path(video).name})")
    # vo_clean.wav has already passed the local/user cleanup stage; do not filter it twice.
    # The embedded-video fallback receives only a gentle rumble cut.
    asli = pcm(sumber, None if vo else "highpass=f=70")
    # Audio clean dikunci ke timeline sumber yang sama dengan .srt/scene_plan.
    offset = float(a.get("vo_clean_offset", 0.0))
    bagian = []
    fade = int(.01 * SR)
    for x, y in R.simpan(plan):
        s = potong_dengan_offset(asli, x, y, offset)
        if len(s) == 0:
            continue
        f = min(fade, len(s) // 2)
        if f:
            s[:f] *= np.linspace(0, 1, f)[:, None]
            s[-f:] *= np.linspace(1, 0, f)[:, None]
        bagian.append(s)
    if not bagian:
        raise SystemExit("Tidak ada rentang audio yang tersisa setelah pemangkasan scene_plan.")
    tulis(tmp / "vok_mentah.wav", np.concatenate(bagian))
    normalkan(tmp / "vok_mentah.wav", tmp / "vok.wav", a["lufs_vokal"], a["true_peak"])
    mix = pcm(tmp / "vok.wav")
    n = len(mix)
    musik = np.zeros_like(mix)
    # BGM: resolve project-local or bundled mood-catalog assets, then FFmpeg sidechain duck.
    if m := plan.get("musik"):
        candidate=(Path(folder)/m).resolve()
        project_root=Path(folder).resolve()
        if not candidate.is_relative_to(project_root):raise SystemExit("Path BGM harus berada di folder proyek.")
        if not candidate.is_file():
            candidate=(ASET/"bgm"/m).resolve()
            if not candidate.is_relative_to((ASET/"bgm").resolve()):raise SystemExit("Path BGM katalog tidak valid.")
        if not candidate.is_file():raise SystemExit(f"BGM tidak ditemukan: {m}. Gunakan file proyek atau katalog assets/bgm.")
        raw_bgm=tmp/"bgm_raw.wav"; ducked=tmp/"bgm_ducked.wav"
        mus=pcm(candidate)
        if len(mus):
            mus=np.tile(mus,(n//len(mus)+1,1))[:n]
            rms=float(np.sqrt(np.mean(mus**2))) or 1.0
            mus *= (10**(a["lufs_musik"]/20))/rms
            tulis(raw_bgm,mus)
            try:
                duck=duck_ffmpeg(raw_bgm,tmp/"vok.wav",ducked,a)
                if len(duck)>n:duck=duck[:n]
                elif len(duck)<n:duck=np.pad(duck,((0,n-len(duck)),(0,0)))
                ramp=np.minimum(1,np.minimum(np.arange(n)/(1.5*SR),(n-np.arange(n))/(2*SR)))
                musik += duck*ramp[:,None]
                print("BGM ducking: FFmpeg sidechaincompress")
            except Exception as exc:
                print("PERINGATAN: FFmpeg sidechaincompress gagal; gunakan fallback envelope:",exc)
                rms=float(np.sqrt(np.mean(mus**2))) or 1.0;mus*=10**(a["lufs_musik"]/20)/rms
                blok=SR//20;env=np.sqrt([np.mean(mix[i:i+blok]**2) for i in range(0,n,blok)])
                target=np.where(env>float(a.get("duck_threshold",.02)),float(a.get("duck_gain",.42)),1.0)
                smooth=np.empty_like(target,dtype=np.float32);smooth[0]=1.0
                attack=math.exp(-blok/(SR*.055));release=math.exp(-blok/(SR*.42))
                for j in range(1,len(target)):
                    coeff=attack if target[j]<smooth[j-1] else release
                    smooth[j]=target[j]+coeff*(smooth[j-1]-target[j])
                g=np.interp(np.arange(n),np.arange(len(smooth))*blok+blok/2,smooth,left=1.0,right=1.0)
                ramp=np.minimum(1,np.minimum(np.arange(n)/(1.5*SR),(n-np.arange(n))/(2*SR)))
                musik += mus*(g*ramp)[:,None]
    efek = np.zeros_like(mix)
    if a["sfx"]:
        for t, nama, vol, pitch in sfx_mapper.peta(plan):
            f = ASET / "sfx" / f"{nama}.wav"
            if not f.is_file():
                print("PERINGATAN: SFX tidak ada:", f.name); continue
            x = pcm(f)
            if not nama.startswith("ambient"):
                x = normal_sfx(x, a["sfx_puncak"])
            s = nada(x, pitch) * (a["sfx_gain"] * vol * a["volume_sfx"])
            i = max(0, int(t * SR)); s = s[:max(0, n - i)]
            if len(s): efek[i:i + len(s)] += s
    batas = 10 ** (a["true_peak"] / 20)
    klip_lunak(efek, batas)
    mix = mix + musik * redam_musik(efek, float(a["duck_sfx"])) + efek
    klip_lunak(mix, batas)
    # Exactly one 48 kHz audio sample frame per output video frame (1600 samples at 30 fps).
    expected=int(round(sum(b-a for a,b in R.simpan(plan))*R.FPS))*(SR//R.FPS)
    if len(mix)>expected: mix=mix[:expected]
    elif len(mix)<expected: mix=np.pad(mix,((0,expected-len(mix)),(0,0)))
    tulis(keluar, mix)
