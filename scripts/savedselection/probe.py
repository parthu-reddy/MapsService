#!/usr/bin/env python3
"""Compose the existing directions proof with its full project Go closure."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from go_closure import project_inputs
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--compose',type=Path);ap.add_argument('--baseline',type=Path);a,args=ap.parse_known_args()
 if bool(a.compose)!=bool(a.baseline):ap.error('--compose and --baseline are required together')
 out=ROOT/'evidence/P10/saved-edit-native-matrix'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOOS='linux',GOARCH='arm64',CGO_ENABLED='0')
 closure_report={};paths=project_inputs(ROOT,ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go',env,['./internal/routing','./cmd/maps-db'],closure_report)
 before={str(p.relative_to(ROOT)):sha(p) for p in paths};before[str(Path(__file__).resolve().relative_to(ROOT))]=sha(Path(__file__))
 if a.compose:
  parent=a.compose.resolve();d=json.loads(parent.read_text());baseline=json.loads((a.baseline/'report.json').read_text())
  # Additional application inputs must match immutable bytes taken before the
  # original execution. New provenance tools themselves are recorded separately.
  for n,h in before.items():
   if n.startswith(('internal/','cmd/')) and n not in d['inputs_sha256'] and baseline['inputs_sha256'].get(n)!=h:raise ValueError('unproven pre-execution input '+n)
 else:
  install_cancellation();argv=[sys.executable,'scripts/directions/probe.py',*args]
  p=owned_run(argv,cwd=ROOT,timeout=3000,grace=45)
  (out/'parent.stdout').write_text(p.stdout);(out/'parent.stderr').write_text(p.stderr)
  data=json.loads(p.stdout[p.stdout.find('{'):]);parent=ROOT/data['evidence'];d=json.loads(parent.read_text())
  if p.returncode:raise ValueError('directions parent failed; original evidence retained')
 if d.get('status')!='passed' or d.get('errors'):raise ValueError('unpassed directions parent')
 if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):raise ValueError('parent source drift')
 if any(sha(ROOT/n)!=h for n,h in before.items()):raise ValueError('closure drift during execution')
 artifacts={str((parent.parent/n).resolve().relative_to(ROOT)):h for n,h in d['artifacts_sha256'].items()}
 if any(sha(ROOT/n)!=h for n,h in artifacts.items()):raise ValueError('parent artifact drift')
 artifacts[str(parent.relative_to(ROOT))]=sha(parent)
 raw=dict(d)
 raw['inputs_sha256']={**d['inputs_sha256'],**before}
 raw['reports']={**d.get('reports',{}),'original-directions':str(parent.relative_to(ROOT))}
 raw['scope']=d['scope']+' Full project Go compilation closure is independently declared and hash-checked. Original runtime/browser counts, first failures and limitations retain their scope.'
 raw['provenance_composition']=dict(composed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),kind='immutable_pre-execution_baseline_comparison' if a.compose else 'closure_frozen_before_runtime',baseline=str(a.baseline) if a.baseline else None,parent_report=str(parent.relative_to(ROOT)),closure=closure_report)
 raw['artifacts_sha256']={os.path.relpath(ROOT/n,out):h for n,h in artifacts.items()}
 (out/'report.json').write_text(json.dumps(raw,indent=2)+'\n')
 print(json.dumps(dict(status='passed',evidence=str((out/'report.json').relative_to(ROOT)),parent=str(parent.relative_to(ROOT)),project_inputs=len(before)),indent=2))
if __name__=='__main__':main()
