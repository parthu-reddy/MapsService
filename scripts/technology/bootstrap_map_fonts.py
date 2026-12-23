#!/usr/bin/env python3
"""Preserve tiny upstream OFL fonts at one immutable commit for the local proof."""
from pathlib import Path
import datetime,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 folder=ROOT/'experiments/P02/cartographic/fonts';lock=folder/'font-lock.json'
 if lock.exists():
  d=json.loads(lock.read_text())
  for f in d['files']:
   if sha(folder/f['file'])!=f['sha256']:raise ValueError('Changed pinned font '+f['file'])
  print('Existing font bytes match immutable lock');return
 run=ROOT/'evidence/P02/font-bootstrap'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);folder.mkdir(parents=True,exist_ok=True);rows=[]
 def fetch(url,name):
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MapsService-local-feasibility'}),timeout=20) as response:
   data=response.read(2_000_001)
  if len(data)>2_000_000:raise ValueError('Tiny asset budget exceeded')
  (run/name).write_bytes(data);return data
 source='https://api.github.com/repos/notofonts/noto-fonts/commits/main';commit=json.loads(fetch(source,'commit.json'))['sha']
 for name,path in [('NotoSans-Regular.ttf','hinted/ttf/NotoSans/NotoSans-Regular.ttf'),('NotoSansKannada-Regular.ttf','hinted/ttf/NotoSansKannada/NotoSansKannada-Regular.ttf'),('NotoSansDevanagari-Regular.ttf','hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf'),*[(f'NotoSans{s}-Regular.ttf',f'hinted/ttf/NotoSans{s}/NotoSans{s}-Regular.ttf') for s in ['Tamil','Telugu','Malayalam','Bengali','Gujarati','Gurmukhi','Oriya']],('OFL.txt','LICENSE')]:
  url='https://raw.githubusercontent.com/notofonts/noto-fonts/'+commit+'/'+path;data=fetch(url,name)
  if name.endswith('.ttf') and data[:4]!=b'\x00\x01\x00\x00':raise ValueError('Expected TrueType font')
  if name=='OFL.txt' and b'SIL OPEN FONT LICENSE Version 1.1' not in data:raise ValueError('Upstream licence mismatch')
  target=folder/name;target.write_bytes(data);rows.append({'file':name,'url':url,'bytes':len(data),'sha256':sha(target),'licence':'OFL-1.1' if name.endswith('.ttf') else 'Full upstream copyright and licence notice'})
 record={'schema_version':1,'commit':commit,'upstream':source,'files':rows,'scope':'Unmodified upstream fonts for isolated local fixture. Preserve OFL/copyright notices with distributed font/glyph assets; no map-data source approval is implied.'};lock.write_text(json.dumps(record,indent=2)+'\n')
 report={**record,'command':['python3','scripts/technology/bootstrap_map_fonts.py'],'inputs_sha256':{str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()},'lock_sha256':sha(lock)};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'commit':commit,'total_bytes':sum(r['bytes'] for r in rows)}))
if __name__=='__main__':main()
