"""Optionally download exact Tabler outline SVGs. Bundled HMS icons still work offline."""
import sys, urllib.request, urllib.error, re
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent/'assets'/'icons'
BASE.mkdir(parents=True,exist_ok=True)
LICENSE_URL='https://raw.githubusercontent.com/tabler/tabler-icons/main/LICENSE'
ICON_URL='https://raw.githubusercontent.com/tabler/tabler-icons/main/icons/outline/{name}.svg'
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'HybridMotionStudio/1.0 (icon-license-sync)'})
    with urllib.request.urlopen(req,timeout=20) as r: return r.read()
def main(names):
    if not names: raise SystemExit('Pakai: python sync_tabler_icons.py smartphone heart-handshake chart-line')
    try:
        license_text=fetch(LICENSE_URL).decode('utf-8')
        (BASE/'TABLER_LICENSE.txt').write_text(license_text,encoding='utf-8')
    except Exception as e: print('Tidak dapat mengambil lisensi Tabler:',e); return 2
    ok=[]
    for name in names:
        if not re.fullmatch(r'[a-z0-9-]+',name): print('Nama dilewati:',name); continue
        try:
            raw=fetch(ICON_URL.format(name=name)).decode('utf-8')
            if '<svg' not in raw or '<script' in raw.lower(): raise ValueError('konten SVG tidak sesuai')
            (BASE/f'{name}.svg').write_text(raw,encoding='utf-8'); ok.append(name)
        except Exception as e: print(f'{name}: gagal diunduh ({e})')
    print(f'{len(ok)} ikon Tabler disinkronkan. Simpan TABLER_LICENSE.txt bersama file SVG.')
    return 0 if ok else 1
if __name__=='__main__': raise SystemExit(main(sys.argv[1:]))
