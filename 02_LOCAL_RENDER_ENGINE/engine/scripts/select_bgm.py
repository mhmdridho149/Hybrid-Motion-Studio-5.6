"""List verified music by mood and copy chosen track to project with metadata."""
import argparse,json,shutil
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent/'assets'/'bgm';CAT=BASE/'catalog.json'
def main():
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True);sp.add_parser('list');q=sp.add_parser('copy');q.add_argument('file');q.add_argument('project');q.add_argument('--name',default='bgm')
 a=p.parse_args();cat=json.loads(CAT.read_text(encoding='utf-8'))
 if a.cmd=='list':
  for x in cat.get('tracks',[]):print(x.get('mood'),x.get('file'),x.get('license'),x.get('title'))
 else:
  item=next((x for x in cat.get('tracks',[]) if x.get('file')==a.file),None)
  if not item or not item.get('verified_by_user'):raise SystemExit('Track belum diverifikasi dan dicatat di catalog.json.')
  src=(BASE/item['file']).resolve();dst=Path(a.project)/f"{a.name}{src.suffix}";dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
  license_sidecar=src.with_suffix(src.suffix+'.LICENSE.txt')
  if license_sidecar.is_file():shutil.copy2(license_sidecar,dst.with_suffix(dst.suffix+'.LICENSE.txt'))
  print('Copied:',dst,'| license:',item.get('license'))
if __name__=='__main__':main()
