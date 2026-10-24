#!/usr/bin/env python3
"""Retained location boundary and typed-client checks for client compatibility."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 out=ROOT/'evidence/P12/compatibility-unit'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'tests/map/location.test.mjs',ROOT/'apps/web/tsconfig.json',ROOT/'apps/web/package-lock.json',*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]};commands=[];errors=[]
 for name,argv in [('location-boundaries',['node','--test','tests/map/location.test.mjs']),('typecheck',['npm','--prefix','apps/web','run','typecheck'])]:
  p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=90);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode))
  if p.returncode:errors.append(name+' failed')
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('Input drift')
 (out/'report.json').write_text(json.dumps(dict(status='failed' if errors else 'passed',errors=errors,commands=commands,inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in out.iterdir() if p.is_file()},scope='Inclusive location receipt-age/uncertainty boundary oracle and current TypeScript client check; no browser/device/service acceptance.',production_ready=False),indent=2)+'\n');print(json.dumps(dict(status='failed' if errors else 'passed',evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
