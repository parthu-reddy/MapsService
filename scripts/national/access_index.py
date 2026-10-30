#!/usr/bin/env python3
"""Stream exact original OSM way access policies into a fixed-width sorted index."""
from pathlib import Path
import os,sys,struct,json,time,datetime as dt,argparse,hashlib,resource,importlib.metadata
os.environ['OSMIUM_POOL_THREADS']='1'
import osmium
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/national')]
from owned_process import install_cancellation

def flags(tags):
    out=0
    conditional=any(t.k.endswith(':conditional') for t in tags)
    for i,keys in enumerate([['vehicle','motor_vehicle','motorcar'],['vehicle','motor_vehicle','hgv'],['vehicle','bicycle'],['foot']]):
        value=tags.get('access','')
        for key in keys:value=tags.get(key,value)
        code=3 if conditional else 1 if value in ['no','private'] else 2 if value=='destination' else 0
        out|=code<<(i*2)
    return out
class Writer(osmium.SimpleHandler):
    def __init__(self,file):super().__init__();self.file=file;self.last=0;self.count=0
    def way(self,w):
        if not self.last<w.id<2**64 or self.count>=40000000:raise ValueError('WAY_ORDER_OR_LIMIT')
        self.file.write(struct.pack('>QI',w.id,flags(w.tags)));self.last=w.id;self.count+=1
        if self.count%1000000==0:print(json.dumps({'operation':'source_way_access_index','stage':'ways','count':self.count}),flush=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--source-sha256',required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();install_cancellation();start=time.monotonic();report={'status':'running','production_admitted':False,'operation':'source_way_access_index'}
    out=a.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    try:
        if importlib.metadata.version('osmium')!='4.3.2':raise ValueError('PINNED_PARSER_REQUIRED')
        if a.source.resolve()!=a.source or a.source.is_symlink() or sha(a.source)!=a.source_sha256:raise ValueError('SOURCE_IDENTITY')
        before=a.source.stat()
        with out.open('xb',buffering=1048576) as f:
            f.write(b'MAPSA001'+a.source_sha256.encode());writer=Writer(f);writer.apply_file(str(a.source),locations=False,filters=[osmium.filter.EntityFilter(osmium.osm.WAY)]);f.flush();os.fsync(f.fileno())
        after=a.source.stat()
        if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns) or sha(a.source)!=a.source_sha256:raise ValueError('SOURCE_CHANGED')
        report.update(status='passed',records=writer.count,bytes=out.stat().st_size,sha256=sha(out),source_sha256=a.source_sha256,scope='Original way access lookup only; no geometry/coverage/admission inference')
    except BaseException as error:report.update(status='failed',cause=str(error) if isinstance(error,ValueError) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-start,max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))})
    report_path=out.with_suffix('.report.json')
    if report_path.exists():report_path=out.with_name(out.name+'.attempt-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')+'.json')
    report_path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
