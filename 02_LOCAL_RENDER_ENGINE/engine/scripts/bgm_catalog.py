"""License-aware Openverse audio search/download. Requires an Openverse OAuth token for API use."""
import argparse,json,os,sys,urllib.parse,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; BGM=ROOT/'assets'/'bgm'; CAT=BGM/'catalog.json'
ALLOWED={'cc0','pdm','by','by-sa','cc-by','cc-by-sa','cc-by-4.0','cc-by-sa-4.0'}
MOODS={'calm-reflective','warm-story','tense-hook','uplifting'}
def api(path,params=None):
    token=os.environ.get('OPENVERSE_TOKEN')
    if not token: raise SystemExit('Set OPENVERSE_TOKEN (OAuth access token) sebelum search. Metadata lisensi tetap wajib diverifikasi di halaman sumber.')
    url='https://api.openverse.org/v1/'+path+'?'+urllib.parse.urlencode(params or {})
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'User-Agent':'HybridMotionStudio/1.0'})
    with urllib.request.urlopen(req,timeout=30) as r:return json.load(r)
def slug(s):
    import re
    return re.sub(r'[^a-z0-9-]+','-',s.lower()).strip('-')[:60] or 'openverse-audio'
def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
    q=sp.add_parser('search');q.add_argument('query');q.add_argument('--mood',default='warm-story',choices=['calm-reflective','warm-story','tense-hook','uplifting']);q.add_argument('--limit',type=int,default=12)
    d=sp.add_parser('download');d.add_argument('id');d.add_argument('--confirm-license',action='store_true');d.add_argument('--mood',default='warm-story',choices=['calm-reflective','warm-story','tense-hook','uplifting'])
    a=p.parse_args()
    if a.cmd=='search':
        data=api('audio/',{'q':a.query,'page_size':max(1,min(30,a.limit)),'license':'cc0,pdm,by,by-sa','fields':'id,title,creator,creator_url,url,foreign_landing_url,license,license_version,license_url,attribution,filesize,extension'})
        results=[]
        for x in data.get('results',[]):
            lic=str(x.get('license','')).lower()
            if lic not in ALLOWED:continue
            results.append(x)
        (BGM/'search-results.json').write_text(json.dumps({'query':a.query,'mood':a.mood,'results':results},ensure_ascii=False,indent=2),encoding='utf-8')
        for x in results:print(f"{x['id']} | {x.get('title')} | {x.get('creator')} | {x.get('license')} | {x.get('foreign_landing_url')}")
        print('Periksa halaman sumber dan lisensi sebelum download. Hasil disimpan di assets/bgm/search-results.json.')
        return 0
    if not a.confirm_license:raise SystemExit('Wajib sertakan --confirm-license setelah memeriksa syarat lisensi di halaman karya.')
    data=json.loads((BGM/'search-results.json').read_text(encoding='utf-8'))
    x=next((x for x in data.get('results',[]) if str(x.get('id'))==str(a.id)),None)
    if not x:raise SystemExit('ID tidak ada di search-results.json. Jalankan search ulang.')
    lic=str(x.get('license','')).lower()
    if lic not in ALLOWED:raise SystemExit('Lisensi tidak termasuk allowlist komersial.')
    url=x.get('url')
    if not url:raise SystemExit('URL unduhan tidak tersedia.')
    ext=(x.get('extension') or 'mp3').lower(); ext=ext if ext in ('wav','mp3','ogg','flac','m4a') else 'mp3'
    folder=BGM/a.mood;folder.mkdir(parents=True,exist_ok=True);dest=folder/f"{slug(x.get('title') or str(a.id))}.{ext}"
    req=urllib.request.Request(url,headers={'User-Agent':'HybridMotionStudio/1.0'})
    with urllib.request.urlopen(req,timeout=90) as r: dest.write_bytes(r.read())
    cat=json.loads(CAT.read_text(encoding='utf-8'))
    meta={'file':str(dest.relative_to(BGM)).replace('\\','/'),'title':x.get('title'),'creator':x.get('creator'),'creator_url':x.get('creator_url'),'source_url':x.get('foreign_landing_url'),'license':lic,'license_version':x.get('license_version'),'license_url':x.get('license_url'),'attribution':x.get('attribution'),'mood':a.mood,'verified_by_user':True}
    meta['sha256']=__import__('hashlib').sha256(dest.read_bytes()).hexdigest()
    (dest.with_suffix(dest.suffix+'.LICENSE.txt')).write_text('BGM LICENSE RECORD\n'+'\n'.join(f'{k}: {v}' for k,v in meta.items()),encoding='utf-8')
    cat['tracks'].append(meta)
    CAT.write_text(json.dumps(cat,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Downloaded:',dest,'| Lisensi:',lic,'| Pastikan atribusi tercantum bila diwajibkan.')
    return 0
if __name__=='__main__':raise SystemExit(main())
