#!/usr/bin/env python3
"""Review actual affected browser A/B measurements and refuse stale final evidence."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from client_evidence import evaluate,digest

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--report',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();parent=a.report.resolve();parent.relative_to(ROOT/'evidence/P06/independent-runs');out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);start=time.monotonic();errors=[];inputs={};artifacts=[]
 def ref(p):return dict(path=str(p.relative_to(ROOT)),sha256=sha(p))
 try:
  d=json.loads(parent.read_text());assert d['status']=='passed' and not d['errors'] and d['stats']['expected']==2 and not any(d['stats'][k] for k in ['skipped','flaky','unexpected'])
  for n,h in d['inputs_sha256'].items():assert sha(ROOT/n)==h,n;inputs[n]=h
  for n,h in d['artifacts_sha256'].items():assert sha(parent.parent/n)==h,n;artifacts.append(ref(parent.parent/n))
  artifacts.append(ref(parent));inputs.update({str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),Path(__file__).parent/'client_evidence.py',ROOT/'tests/contract/test_client_evidence.py']})
  files=list(parent.parent.rglob('client-measurements.json'));assert len(files)==1
  measurement=json.loads(files[0].read_text());assert measurement['status']=='passed' and len(measurement['measurements'])==2 and measurement['native_maxzoom']==14 and measurement['ui_maxzoom']==22
  for phase in measurement['measurements']:
   assert [c['zoom'] for c in phase['cells']]==[0,8,12,14,22]
   assert all(c['used_js_heap_bytes']>0 and c['total_js_heap_bytes']>=c['used_js_heap_bytes'] for c in phase['cells'])
  aphase,bphase=measurement['measurements'];dense=bphase['cells'][3]['rendered_ids']['boundaries'];assert dense==sorted('osm:way:'+str(600+i) for i in range(128));assert 'osm:way:1' in aphase['cells'][3]['rendered_ids']['roads']
  assert not measurement['oversized'] and all(p['body_bytes']<=measurement['review_limit_bytes'] for p in measurement['payloads'])
  # Browser headers independently retain wire Content-Length and encoding;
  # decoded body size is kept separate and never renamed network latency.
  diagnostics=[]
  for path in parent.parent.rglob('diagnostics.json'):diagnostics.extend(json.loads(path.read_text()).get('requests',[]))
  wire=[]
  for p in measurement['payloads']:
   rows=[r for r in diagnostics if r['url']==p['url'] and r.get('status')==p['status']]
   lengths={int(r.get('responseHeaders',{}).get('content-length','-1')) for r in rows};assert len(lengths)==1 and min(lengths)>=0
   encodings={r.get('responseHeaders',{}).get('content-encoding','identity') for r in rows};assert len(encodings)==1
   wire.append({**p,'network_body_bytes':next(iter(lengths)),'content_encoding':next(iter(encodings))})
  server={k:h for k,h in d['build_sha256'].items() if Path(k).name in ['maps-assets','maps-public']}
  renderer={k:h for k,h in inputs.items() if 'maplibre-gl/dist/' in k};assert renderer and len(server)==2
  context=dict(server_sources=server,renderer=renderer,styles=aphase['style'],data=d['tile_revision'],browser=d['browser_revisions'],workload=dict(zooms=[0,8,12,14,22],hosting_base=d['selection']['base'],project='chromium-desktop'),measurements_sha256=digest(aphase['cells']))
  old=dict(status='passed',errors=[],context=context,correctness=True,measurements=aphase['cells'])
  current={**context,'styles':bphase['style'],'data':d['dense_tile_revision'],'measurements_sha256':digest(bphase['cells'])}
  fresh=dict(status='passed',errors=[],context=current,correctness=True,measurements=bphase['cells'])
  refused=evaluate(old,current);accepted=evaluate(fresh,current)
  assert not refused['eligible'] and {'stale_styles','stale_data'}<=set(refused['reasons']) and accepted['eligible'] and not accepted['capacity_rated']
  packet=dict(status='passed',errors=[],prior_client=old,current_client=fresh,old_evidence_decision=refused,current_evidence_decision=accepted,network_payloads=wire,total_network_body_bytes=sum(p['network_body_bytes'] for p in wire),decoded_body_bytes=sum(p['body_bytes'] for p in wire),seam_proof='Parent selected actual four-tile road/polygon/pinned label pixels in streets/dark; all encoded/decoded seam bytes separately checked.',final_capacity_decision='Blocked: rated/soak, all full source/operator and final capacity prerequisites remain open. Current measured context may enter review only.',scope='Actual affected client style/data A/B measurements and stale approval refusal; no mixed-release evidence or capacity rating.')
  (out/'review.json').write_text(json.dumps(packet,indent=2)+'\n');artifacts.append(ref(out/'review.json'))
 except (OSError,ValueError,KeyError,AssertionError,TypeError) as e:errors.append(str(e) if isinstance(e,AssertionError) else type(e).__name__)
 report=dict(status='failed' if errors else 'passed',operation='client_evidence_review',stage='finish',run_id=out.name,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),duration_seconds=time.monotonic()-start,inputs_sha256=inputs,artifacts=artifacts,errors=errors,production_ready=False,scope='Complete original local dense/sparse payload and stale affected-client evidence review. All raw native/browser proofs retained; no capacity, physical device, source or Java admission.')
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors)));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
