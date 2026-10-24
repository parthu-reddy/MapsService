#!/usr/bin/env python3
"""Reuse a reviewed visual only when the final browser screenshot pixels match exactly."""
from pathlib import Path
from PIL import Image,ImageChops
import argparse,datetime as dt,hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ['prior','root','subpath']:ap.add_argument('--'+name,type=Path,required=True)
 a=ap.parse_args();a.prior=a.prior.resolve();a.root=a.root.resolve();a.subpath=a.subpath.resolve();prior=json.loads(a.prior.read_text());run=ROOT/'evidence/P07/explorer-visual-reuse'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);reviewed=[];files={a.prior.resolve()};errors=[]
 if prior['status']!='passed':raise ValueError('prior visual not passed')
 for name,h in prior['artifacts_sha256'].items():
  p=ROOT/name
  if sha(p)!=h:raise ValueError('prior artifact drift')
  files.add(p)
 for row in prior['reviewed_images']:
  project=Path(row['source']).parent.name.split('API-')[-1];report=a.subpath if project=='webkit-ios-emulated' else a.root;r=json.loads(report.read_text())
  if r['status']!='passed' or r['stats']['expected']!=40:raise ValueError('current browser report incomplete')
  current=next((report.parent/'artifacts').glob('*search-pages*'+project+'/final.png'));old=ROOT/row['source'];left=Image.open(old).convert('RGBA');right=Image.open(current).convert('RGBA')
  equal=left.size==right.size and ImageChops.difference(left,right).getbbox(alpha_only=False) is None
  reviewed.append(dict(project=project,prior=str(old.relative_to(ROOT)),current=str(current.relative_to(ROOT)),same_dimensions=left.size==right.size,exact_pixels_equal=equal))
  if not equal:errors.append(project+' changed; fresh visual review required')
  files.update([report.resolve(),current,old])
 result=dict(status='failed' if errors else 'passed',errors=errors,reviewed_images=reviewed,scope='Exact RGBA pixel comparisons preserve the existing manual desktop/Android/iOS visual review after the picker-only event-priority correction. Current interaction behavior is separately tested by the final 80-cell browser inventory. No repeated manual journey, physical device or actual-source acceptance.',inputs_sha256={str(Path(__file__).resolve().relative_to(ROOT)):sha(Path(__file__))},artifacts_sha256={str(p.relative_to(ROOT)):sha(p) for p in files})
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(run/'report.json');return bool(errors)
if __name__=='__main__':raise SystemExit(main())
