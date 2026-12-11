#!/usr/bin/env python3
"""Retain bounded current analysis race/contract tests, including first failures."""
from pathlib import Path
import datetime as dt,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P12/analysis-unit'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 paths=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',*[p for f in ['internal/routing','internal/routinggraph','internal/routinganalysis','internal/platform/httpapi'] for p in (ROOT/f).glob('*.go')]]
 report=dict(status='running',commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths})
 go=str(Path(os.environ.get('GOROOT',ROOT/'.tools/go/go1.27.5-darwin-arm64/go'))/'bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=os.environ.get('GOCACHE',str(ROOT/'.tools/go-cache')))
 for name,argv in [('race',[go,'test','-race','-count=1','-timeout=60s','-json','./internal/routinganalysis','./internal/routing','./internal/routinggraph','./internal/platform/httpapi']),('vet',[go,'vet','-tags','integration','./internal/routinganalysis','./internal/routing','./internal/routinggraph'])]:
  try:p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=90);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(argv=argv,exit_code=code))
  if code:report['errors'].append(name+' failed')
 report['status']='failed' if report['errors'] else 'passed';report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())
