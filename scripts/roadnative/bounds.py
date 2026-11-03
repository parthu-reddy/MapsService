#!/usr/bin/env python3
"""Independent catalogue total-vertex boundaries and literal legacy byte oracle."""
from pathlib import Path
import datetime as dt,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/native-road-bounds'/rid;work=ROOT/'.tools/P10/native-road-bounds'/rid;out.mkdir(parents=True);work.mkdir(parents=True)
 fixture=ROOT/'tests/fixtures/road-catalog-bounds.go.snapshot';(work/'main.go').write_bytes(fixture.read_bytes())
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly')
 argv=[str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'),'run',str(work/'main.go')]
 p=subprocess.run(argv,cwd=ROOT,env=env,capture_output=True,text=True,timeout=90);(out/'stdout').write_text(p.stdout);(out/'stderr').write_text(p.stderr)
 inputs=[Path(__file__),fixture,ROOT/'go.mod',ROOT/'go.sum',ROOT/'internal/roads/catalog.go']
 d=dict(status='passed' if p.returncode==0 else 'failed',errors=[] if p.returncode==0 else ['catalogue bound/golden oracle failed'],commands=[dict(argv=argv,exit_code=p.returncode)],inputs_sha256={str(q.relative_to(ROOT)):sha(q) for q in inputs},artifacts_sha256={n:sha(out/n) for n in ['stdout','stderr']},scope='Independent valid 8191/8192/8193 total-vertex inputs and exact literal legacy canonical-byte oracle; no product/source/production claim.')
 (out/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(p.returncode)
if __name__=='__main__':sys.exit(main())
