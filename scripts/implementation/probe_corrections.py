#!/usr/bin/env python3
"""P10-W06 correction/rebinding/transfer native composition, preserving exact-current selective runs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def valid(p):
 d=json.loads(p.read_text())
 return (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) and not d.get('errors') and all(sha(ROOT/n)==h for n,h in d['inputs_sha256'].items()) and all(sha(p.parent/n)==h for n,h in d['artifacts_sha256'].items())
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--roads',type=Path);ap.add_argument('--saved',type=Path);ap.add_argument('--metadata',type=Path);a=ap.parse_args();run=ROOT/'evidence/P10/correction-native'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 install_cancellation();reports={};commands=[];errors=[]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/implementation/check_transfer_schema.mjs',ROOT/'contracts/schemas/metadata-transfer.schema.json',ROOT/'contracts/schemas/metadata-record.schema.json',ROOT/'scripts/dev/owned_process.py',*[p for f in ['internal/metadata','internal/roads','internal/savedroutes','internal/inspection','internal/access','internal/platform/database'] for p in (ROOT/f).rglob('*') if p.suffix in {'.go','.sql'}]]}
 schema=owned_run(['node','scripts/implementation/check_transfer_schema.mjs'],cwd=ROOT,timeout=30)
 (run/'schema.stdout').write_text(schema.stdout);(run/'schema.stderr').write_text(schema.stderr);commands.append(dict(name='schema',exit_code=schema.returncode))
 if schema.returncode:errors.append('Transfer schema failed')
 for name,argv,prior in [('contracts',['python3','scripts/testing/run.py','--package','./internal/metadata','--package','./internal/roads','--package','./internal/savedroutes','--package','./internal/inspection'],None),('metadata',['make','metadata-editor-test'],a.metadata),('roads',['make','roads-test'],a.roads),('saved',['make','saved-routes-test'],a.saved)]:
  if prior and valid(prior.resolve()):reports[name]=str(prior.resolve().relative_to(ROOT));commands.append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=reports[name]));continue
  p=owned_run(argv,cwd=ROOT,timeout=600);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode))
  try:
   v=json.loads(p.stdout[p.stdout.find('{'):]);rel=v['evidence'];reports[name]=rel if rel.endswith('/report.json') else rel+'/report.json'
  except (ValueError,KeyError):errors.append('missing report '+name)
  if p.returncode:errors.append(name+' failed');break
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('input drift')
 d=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,reports=reports,inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())
