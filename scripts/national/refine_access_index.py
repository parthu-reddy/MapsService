#!/usr/bin/env python3
"""Refine only conditional-tag way policies from the same pinned original PBF."""
from pathlib import Path
import os,sys,struct,json,time,datetime as dt,argparse,hashlib,resource,importlib.metadata,shutil
os.environ['OSMIUM_POOL_THREADS']='1'
import osmium
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation
KEYS=[['vehicle','motor_vehicle','motorcar'],['vehicle','motor_vehicle','hgv'],['vehicle','bicycle'],['foot']]
def mode_flags(tags):
 out=0
 for i,keys in enumerate(KEYS):
  value=tags.get('access','')
  for key in keys:value=tags.get(key,value)
  relevant=['access',*keys]
  if i<3:relevant+=['oneway']
  if i==1:relevant+=['maxheight','maxwidth','maxlength','maxweight','maxaxleload']
  conditional=any(key+':conditional' in tags for key in relevant)
  code=3 if conditional else 1 if value in ['no','private'] else 2 if value=='destination' else 0
  out|=code<<(2*i)
 return out
class Ways(osmium.SimpleHandler):
 def __init__(self,rows):super().__init__();self.rows=rows;self.seen=set();self.excerpts=[]
 def way(self,w):
  if w.id not in self.rows:raise ValueError('NATIVE_ID_MISMATCH')
  tags=dict(w.tags);self.rows[w.id][1]=mode_flags(tags);self.seen.add(w.id)
  if len(self.excerpts)<12:self.excerpts.append({'id':str(w.id),'tags':tags,'flags':self.rows[w.id][1]})
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',required=True,type=Path);ap.add_argument('--prior',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();install_cancellation();start=time.monotonic();report={'status':'running','scope':'Mode-relevant conditional access only, not a source/road-law admission'};out=a.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
 try:
  if out.exists() or out.with_suffix('.report.json').exists():raise ValueError('OUTPUT_EXISTS')
  if importlib.metadata.version('osmium')!='4.3.2':raise ValueError('PINNED_PARSER_REQUIRED')
  prior=json.loads(a.prior.with_suffix('.report.json').read_text());assert prior['status']=='passed' and sha(a.prior)==prior['sha256'] and sha(a.source)==prior['source_sha256']
  rows={};number=0
  with a.prior.open('rb') as f:
   header=f.read(72);assert header==b'MAPSA001'+prior['source_sha256'].encode()
   while block:=f.read(12*65536):
    for way,flags in struct.iter_unpack('>QI',block):
     if flags==255:rows[way]=[72+number*12,255]
     number+=1
  assert len(rows)<=500000
  handler=Ways(rows);handler.apply_file(str(a.source),locations=False,filters=[osmium.filter.IdFilter(rows.keys())]);assert len(handler.seen)==len(rows) and sha(a.source)==prior['source_sha256']
  with a.prior.open('rb') as source,out.open('xb') as target:shutil.copyfileobj(source,target,1<<20)
  with out.open('r+b') as f:
   for way,(offset,flags) in rows.items():f.seek(offset+8);f.write(struct.pack('>I',flags))
   f.flush();os.fsync(f.fileno())
  report.update(status='passed',source_sha256=prior['source_sha256'],sha256=sha(out),bytes=out.stat().st_size,records=number,conditional_ways=len(rows),changed=sum(flags!=255 for _,flags in rows.values()),original_tag_excerpts=handler.excerpts,prior_sha256=prior['sha256'],policy_version='mode-relevant-access-v2')
 except BaseException as e:report.update(status='failed',cause=str(e) if isinstance(e,ValueError) else type(e).__name__)
 report.update(elapsed_seconds=time.monotonic()-start,max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256={'scripts/national/refine_access_index.py':sha(Path(__file__))});receipt=out.with_suffix('.report.json')
 if receipt.exists():receipt=out.with_name(out.name+'.attempt-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')+'.json')
 receipt.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['original_tag_excerpts','inputs_sha256']}));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
