#!/usr/bin/env python3
"""Capture bounded Go candidate unit/race/vet results, including every failure."""
from pathlib import Path
import datetime,hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[2]
def main():
 run=ROOT/'evidence/P02/routing-unit'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);module=ROOT/'experiments/P02/routing';go=str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'));commands=[];events=[]
 for name,argv in [('tests',[go,'test','-race','-count=1','-timeout=30s','-json','./...']),('vet',[go,'vet','./...'])]:
  p=subprocess.run(argv,cwd=module,env=env,capture_output=True,text=True,timeout=60);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append({'name':name,'argv':argv,'exit_code':p.returncode})
  if name=='tests':events=[json.loads(l) for l in p.stdout.splitlines() if l.startswith('{')]
 failed=[e.get('Test') for e in events if e.get('Action')=='fail'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();report={'passed':all(c['exit_code']==0 for c in commands),'commands':commands,'failed_tests':failed,'top_level_tests_passed':sum(e.get('Action')=='pass' and 'Test'in e and '/'not in e['Test'] for e in events),'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in module.rglob('*') if p.is_file()},'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()},'scope':'Go P02 engineering candidate tests only; excludes first-party product API or source/production acceptance'};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'passed':report['passed'],'failed_tests':failed,'failure_messages':[e.get('Output') for e in events if e.get('Output') and ('metadata_test.go:' in e['Output'] or 'client_test.go:' in e['Output'])]},indent=2));return not report['passed']
if __name__=='__main__':raise SystemExit(main())
