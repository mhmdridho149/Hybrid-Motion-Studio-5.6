"""Subject matting lokal. Default: MODNet ONNX (ringan + tepi rambut lebih halus).
Fallback opsional: rembg U2-NetP, MediaPipe, RVM. Tidak mengunduh model saat import;
model diunduh/ditaruh saat opsi matting pertama kali dipakai.
"""
from __future__ import annotations
from pathlib import Path
import os
import numpy as np

ASSET = Path(__file__).resolve().parent.parent / "assets"

class RembgU2NetP:
    def __init__(self, max_width=576, edge_feather=1.2):
        import cv2
        from rembg import new_session
        self.cv2=cv2
        # Explicit CPU provider prevents silent CUDA allocation on low-spec Windows systems.
        try:
            self.session=new_session("u2netp", providers=["CPUExecutionProvider"])
        except TypeError:
            self.session=new_session("u2netp")
        self.max_width=max(320,min(768,int(max_width)))
        self.edge_feather=max(0.0,min(4.0,float(edge_feather)))
        self.prev=None
        self.nama=f"rembg U2-NetP CPU (maks {self.max_width}px)"

    def reset(self): self.prev=None

    def alpha(self,bgr):
        import cv2
        from rembg import remove
        rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
        h,w=rgb.shape[:2]
        scale=min(1.0,self.max_width/max(1,w))
        if scale<1:
            small=cv2.resize(rgb,(max(2,int(w*scale)),max(2,int(h*scale))),interpolation=cv2.INTER_AREA)
        else: small=rgb
        mask=remove(small,session=self.session,only_mask=True,post_process_mask=True)
        if hasattr(mask,"convert"):
            mask=np.asarray(mask.convert("L"))
        else: mask=np.asarray(mask)
        if mask.ndim==3: mask=mask[:,:,0]
        if mask.dtype!=np.uint8: mask=np.clip(mask*255 if mask.max()<=1.0 else mask,0,255).astype(np.uint8)
        if mask.shape[:2]!=(h,w): mask=cv2.resize(mask,(w,h),interpolation=cv2.INTER_CUBIC)
        # Soft threshold + edge feather; preserves a natural antialiased boundary.
        m=np.clip((mask.astype(np.float32)-18)/219,0,1)
        m=cv2.GaussianBlur(m,(0,0),max(.25,self.edge_feather))
        if self.prev is not None:
            m=.78*m+.22*self.prev
        self.prev=m
        return np.clip(m*255,0,255).astype(np.uint8)

class MediaPipe:
    """Optional fallback. On Python 3.13/Windows availability depends on wheel release."""
    def __init__(self):
        import cv2, mediapipe as mp
        self.cv2=cv2; self.mp=mp; self.prev=None
        if hasattr(mp,"solutions"):
            self.seg=mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=0); self.task=None
        else:
            model=ASSET/"models"/"selfie_segmenter.tflite"
            if not model.is_file(): raise RuntimeError("selfie_segmenter.tflite tidak ditemukan")
            from mediapipe.tasks.python import BaseOptions,vision
            self.seg=None; self.task=vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=str(model)),output_confidence_masks=True))
        self.nama="MediaPipe Selfie Segmentation (CPU)"
    def reset(self): self.prev=None
    def alpha(self,bgr):
        import cv2
        rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
        if self.seg: m=self.seg.process(rgb).segmentation_mask
        else:
            r=self.task.segment(self.mp.Image(image_format=self.mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb))); m=r.confidence_masks[-1].numpy_view().squeeze()
        m=np.asarray(m,dtype=np.float32)
        if m.shape[:2]!=bgr.shape[:2]: m=cv2.resize(m,(bgr.shape[1],bgr.shape[0]))
        m=cv2.GaussianBlur(np.clip((m-.22)/.62,0,1),(0,0),1.35)
        if self.prev is not None: m=.75*m+.25*self.prev
        self.prev=m
        return (m*255).astype(np.uint8)

class RVM:
    """Legacy RVM optional backend; CPU mode deliberately opt-in for memory safety."""
    def __init__(self):
        import torch
        if not torch.cuda.is_available() and not os.environ.get("HMS_ALLOW_RVM_CPU"):
            raise RuntimeError("RVM CPU dinonaktifkan; pakai rembg U2-NetP atau aktifkan HMS_ALLOW_RVM_CPU=1.")
        models=[ASSET/"models"/f"{n}.torchscript" for n in ("rvm_mobilenetv3_fp32","rvm_resnet50_fp32")]
        model=next((p for p in models if p.is_file()),None)
        if not model: raise RuntimeError("Model RVM lokal tidak ditemukan")
        self.torch=torch; self.dev="cuda" if torch.cuda.is_available() else "cpu"
        self.model=torch.jit.load(str(model),map_location=self.dev).eval(); self.r=[None]*4; self.nama=f"RVM {model.stem} ({self.dev})"
    def reset(self): self.r=[None]*4
    def alpha(self,bgr):
        import cv2
        t=self.torch
        with t.no_grad():
            x=t.from_numpy(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)).to(self.dev).permute(2,0,1).unsqueeze(0).float()/255
            _,pha,*self.r=self.model(x,*self.r,0.375)
            return pha[0,0].mul(255).clamp(0,255).byte().cpu().numpy()

class Modnet:
    """MODNet ONNX portrait matting: lebih ringan dari u2net penuh dan lebih presisi dari u2netp.

    Membutuhkan file `assets/models/modnet.onnx`. Jika belum ada, engine mencoba mengunduh
    dari env `HMS_MODNET_URL`; bila tidak diset, error instruktif (lalu fallback ke backend lain).
    Runtime memakai onnxruntime CPUExecutionProvider. Bukan model video-temporal, jadi
    dipasangkan dengan SampledMatte (sampling + temporal blend).
    """
    INPUT = 512
    MEAN = np.float32(0.5)
    STD = np.float32(0.5)

    def __init__(self, max_width=576, edge_feather=1.2):
        import onnxruntime as ort
        self.model_path = self._ensure_model()
        self.session = ort.InferenceSession(str(self.model_path), providers=["CPUExecutionProvider"])
        self.in_name = self.session.get_inputs()[0].name
        self.max_width = max(320, min(768, int(max_width)))
        self.edge_feather = max(0.0, min(4.0, float(edge_feather)))
        self.nama = f"MODNet ONNX CPU (input {self.INPUT}px)"

    @staticmethod
    def _resolve_url():
        url = os.environ.get("HMS_MODNET_URL")
        if url and url.strip():
            return url.strip()
        cfg = ASSET / "models" / "matting_url.txt"
        if cfg.is_file():
            for line in cfg.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    return line
        return None

    @classmethod
    def _ensure_model(cls):
        p = ASSET / "models" / "modnet.onnx"
        if p.is_file():
            return p
        url = cls._resolve_url()
        if url:
            import urllib.request
            p.parent.mkdir(parents=True, exist_ok=True)
            print(f"Mengunduh model MODNet dari {url} ...")
            urllib.request.urlretrieve(url, p)
            return p
        raise RuntimeError(
            "Model MODNet tidak ditemukan (engine/assets/models/modnet.onnx). Taruh file .onnx di sana, "
            "set env HMS_MODNET_URL, atau buat engine/assets/models/matting_url.txt berisi URL model; "
            "atau jalankan 0c_unduh_model_matting.bat.")

    def reset(self):
        pass

    def alpha(self, bgr):
        import cv2
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        proc = cv2.resize(rgb, (self.INPUT, self.INPUT), interpolation=cv2.INTER_AREA)
        x = proc.astype(np.float32) / 255.0
        x = (x - self.MEAN) / self.STD
        x = np.transpose(x, (2, 0, 1))[None, ...].astype(np.float32)
        out = self.session.run(None, {self.in_name: x})[0]
        m = np.squeeze(out)
        if m.ndim == 3:  # (C,H,W) -> ambil kanal pertama
            m = m[0]
        m = np.clip(m.astype(np.float32), 0.0, 1.0)
        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
        if self.edge_feather > 0:
            m = cv2.GaussianBlur(m, (0, 0), self.edge_feather * 0.6)
        return (m * 255).astype(np.uint8)


class SampledMatte:
    """Infer sparsely and soften mask updates to reduce CPU spikes and edge flicker."""
    def __init__(self,backend,sample_every=5):
        self.backend=backend; self.sample_every=max(1,min(8,int(sample_every)))
        self.current=None; self.target=None; self.last_sample=-1; self.index=-1; self.blend_left=0
        self.nama=backend.nama+f"; inferensi 1/{self.sample_every} frame + temporal blend"
    def reset(self):
        self.backend.reset(); self.current=None; self.target=None; self.last_sample=-1; self.index=-1; self.blend_left=0
    def alpha(self,bgr,index=None):
        idx=(self.index+1) if index is None else int(index); self.index=idx
        if self.current is None:
            self.current=self.backend.alpha(bgr).astype(np.float32); self.target=self.current.copy(); self.last_sample=idx
        elif idx-self.last_sample>=self.sample_every:
            self.target=self.backend.alpha(bgr).astype(np.float32); self.last_sample=idx; self.blend_left=self.sample_every
        if self.blend_left>0:
            self.current += (self.target-self.current)/self.blend_left
            self.blend_left-=1
        return np.clip(self.current,0,255).astype(np.uint8)

def buat(mode="auto",max_width=576,sample_every=5,edge_feather=1.2):
    """mode auto|modnet|rembg|u2netp|mediapipe|rvm|tanpa. Default auto = MODNet lalu fallback."""
    if mode=="tanpa": return None
    choices={"modnet":Modnet,"rembg":RembgU2NetP,"u2netp":RembgU2NetP,"mediapipe":MediaPipe,"rvm":RVM}
    # "modnet" (default) tetap punya rantai cadangan bila model belum tersedia.
    order=[("modnet",Modnet),("rembg",RembgU2NetP),("mediapipe",MediaPipe),("rvm",RVM)] if mode in ("auto","modnet") else [(mode,choices.get(mode,Modnet))]
    for name,cls in order:
        try:
            obj=cls(max_width=max_width,edge_feather=edge_feather) if cls in (RembgU2NetP,Modnet) else cls()
            return SampledMatte(obj,sample_every)
        except Exception as exc:
            print(f"matting {name} tidak tersedia: {exc}")
    return None
