#!/usr/bin/env python3
"""Reproduce bounded postal inventory/tests and compare immutable candidate bytes."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--pins',default='');args=ap.parse_args()
 run=ROOT/'evidence/P01/postal-inspection'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 receipt=ROOT/'evidence/P01/resource-receipts/20261019T084822.369267Z/receipt.json';files=[f for f in json.loads(receipt.read_text())['files'] if f['name'].endswith('.geojson')]
 env=dict(os.environ,GOCACHE=str(ROOT/'.tools/go-cache'));go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');commands=[]
 report={'scope':'Bounded read-only inventory of supplied candidates; no national import/build or admission','at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selected_sample_pins':args.pins,'commands':commands,'errors':[],'production_admitted':False}
 try:
  sequence=[([go,'test','-v','./...'],ROOT/'tools/postal-inspect'),([go,'build','-o',str(ROOT/'.tools/postal-inspect'),'.'],ROOT/'tools/postal-inspect')]
  for i,f in enumerate(files):
   stored=ROOT/'data/originals/sha256'/f['sha256'][:2]/f['sha256']/'original'
   if sha(stored)!=f['sha256']:raise ValueError('Stored source no longer matches receipt')
   sequence.append(([str(ROOT/'.tools/postal-inspect'),'-file',str(stored),'-report',str(run/f'{i}-inspection.json'),'-sample',str(run/f'{i}-sample.geojson'),'-index',str(run/f'{i}-index.json'),'-pins',args.pins],ROOT))
  for i,(argv,cwd) in enumerate(sequence):
   p=subprocess.run(argv,cwd=cwd,env=env,text=True,capture_output=True,timeout=60);(run/f'command-{i}.log').write_text(p.stdout+p.stderr);commands.append({'argv':argv,'cwd':str(cwd),'exit_code':p.returncode})
   if p.returncode:raise RuntimeError('Command failed; raw log retained')
  a,b=[{row['pin']:row for row in json.loads((run/f'{i}-index.json').read_text())} for i in range(2)]
  report.update(only_in_a=sorted(a.keys()-b.keys()),only_in_b=sorted(b.keys()-a.keys()),changed_features=[{'pin':k,'a':a[k],'b':b[k]} for k in sorted(a.keys()&b.keys()) if a[k]['normalized_feature_sha256']!=b[k]['normalized_feature_sha256'] or a[k]['geometry_type']!=b[k]['geometry_type']],properties_differ=sum(a[k]['properties_sha256']!=b[k]['properties_sha256'] for k in a.keys()&b.keys()),normalized_geometries_differ=sum(a[k]['normalized_geometry_sha256']!=b[k]['normalized_geometry_sha256'] for k in a.keys()&b.keys()),outcome='inventory_completed_not_admitted')
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),receipt,*[p for p in (ROOT/'tools/postal-inspect').glob('*') if p.is_file()]]};report['source_sha256']={f['name']:f['sha256'] for f in files};report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':report['errors']},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
