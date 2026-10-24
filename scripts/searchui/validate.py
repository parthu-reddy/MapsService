#!/usr/bin/env python3
"""Retain focused search/UI checks and source identities without claiming E2E."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P11/ui-validation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 inputs=[Path(__file__),ROOT/'docs/development/SEARCH-UI.md',*list((ROOT/'tests/map').glob('*.mjs')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]
 hashes={str(p.relative_to(ROOT)):sha(p) for p in inputs};commands=[];errors=[]
 for name,argv in [('models',['node','--test',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/map').glob('*.mjs'))]]),('typecheck',['npm','--prefix','apps/web','run','typecheck']),('runner-compile',['python3','-m','py_compile','scripts/searchui/probe.py','scripts/directions/probe.py','scripts/directions/browser.py'])]:
  at=dt.datetime.now(dt.timezone.utc).isoformat();p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=90)
  (run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode,started_at_utc=at))
  if p.returncode:errors.append(name+' failed')
 if any(sha(ROOT/n)!=h for n,h in hashes.items()):errors.append('input drift')
 d=dict(status='failed' if errors else 'passed',commands=commands,errors=errors,inputs_sha256=hashes,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
