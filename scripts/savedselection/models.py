#!/usr/bin/env python3
"""Affected current directions/saved-path browser model checks with full inputs."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,time
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 out=ROOT/'evidence/P10/saved-selection-models'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 paths=[Path(__file__),ROOT/'tests/map/directions.test.mjs',ROOT/'tests/map/workflows.test.mjs',ROOT/'apps/web/package-lock.json',*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};argv=['node','--test','tests/map/directions.test.mjs','tests/map/workflows.test.mjs'];started=dt.datetime.now(dt.timezone.utc);at=time.monotonic()
 p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=60);(out/'models.stdout').write_text(p.stdout);(out/'models.stderr').write_text(p.stderr)
 errors=[]
 if p.returncode:errors.append('affected model checks failed')
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('input drift')
 d=dict(status='failed' if errors else 'passed',commands=[dict(argv=argv,exit_code=p.returncode)],errors=errors,inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in out.iterdir()},started_at_utc=started.isoformat(),finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),elapsed_seconds=time.monotonic()-at,scope='Five affected Node direction/saved-path/link model checks. No browser/native/source/product acceptance.')
 (out/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
