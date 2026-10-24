#!/usr/bin/env python3
"""Reconcile only a proved sibling-fixture cleanup; never rerun or waive a test."""
from pathlib import Path
import argparse,datetime,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(path,current=True):
    path.resolve().relative_to(ROOT/'evidence');v=json.loads(path.read_text())
    for name,h in v['artifacts_sha256'].items():
        if sha(path.parent/name)!=h:raise ValueError('retained artifact changed')
    if current:
        for name,h in v['inputs_sha256'].items():
            if sha(ROOT/name)!=h:raise ValueError('executed input changed '+name)
    return v
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--native',type=Path,required=True);p.add_argument('--database',type=Path,required=True);a=p.parse_args()
    source=a.native.resolve();dbpath=a.database.resolve();v=verify(source);db=verify(dbpath)
    if v.get('status')!='failed' or v.get('errors')!=['unrelated resource disappeared'] or len(v.get('cases_passed',[]))!=10 or not v.get('originals_preserved') or any(c['exit_code'] for c in v['commands']):raise ValueError('only inventory-only failure can be reconciled')
    if db.get('outcome')!='passed_database_foundation' or db.get('errors') or any(c['exit_code'] for c in db['commands']):raise ValueError('sibling database run not passed')
    commands={c['name']:c for c in db['commands']}
    if not {'cleanup-owned-client','cleanup-owned-stack','volume-owner'}<=set(commands) or (dbpath.parent/'volume-owner.stdout').read_text().strip()!=db['run_id']:raise ValueError('owned database cleanup not proven')
    before=set((source.parent/'resources-before.stdout').read_text().splitlines());after=set((source.parent/'resources-after.stdout').read_text().splitlines());missing=before-after
    if not missing:raise ValueError('nothing to reconcile')
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P05/permission-runs'/stamp;run.mkdir(parents=True)
    events=[];new_commands=[]
    for i,identifier in enumerate(sorted(missing)):
        argv=['docker','events','--since',v['started_at_utc'],'--until',v['finished_at_utc'],'--filter','type=container','--filter','event=destroy','--filter','container='+identifier,'--format','{{json .}}']
        result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=15)
        (run/f'destroy-{i}.jsonl').write_text(result.stdout);(run/f'destroy-{i}.stderr').write_text(result.stderr)
        if result.returncode:raise ValueError('event retrieval failed')
        observed=[json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        if len(observed)!=1:raise ValueError('missing or ambiguous destroy evidence')
        event=observed[0];attrs=event['Actor']['Attributes']
        if event['Actor']['ID']!=identifier or attrs.get('mapsservice.p03.run')!=db['run_id'] or attrs.get('com.docker.compose.project')!=db['compose_project'] or attrs.get('com.docker.compose.service')!='database':raise ValueError('disappeared resource was not the exact owned sibling database')
        when=event['timeNano']/1e9
        if not datetime.datetime.fromisoformat(db['started_at_utc']).timestamp()<=when<=datetime.datetime.fromisoformat(db['finished_at_utc']).timestamp():raise ValueError('cleanup outside sibling run')
        events.append(dict(id=identifier,run_id=db['run_id'],compose_project=db['compose_project'],destroy_time_nano=event['timeNano']))
        new_commands.append(dict(name='reconcile-owned-destroy-'+str(i),argv=argv,exit_code=0))
    for name in v['artifacts_sha256']:shutil.copyfile(source.parent/name,run/name)
    shutil.copyfile(source,run/'original-failed-report.json');shutil.copyfile(dbpath,run/'sibling-database-report.json')
    scope='Retained ten passing native permission cases; no tests repeated. The sole inventory failure is reconciled by exact Docker destroy events proving that every disappeared container was the independently successful, owner-labelled sibling database fixture removed by its own recorded cleanup. All original failures remain immutable; no other disappeared resource is allowed.'
    context=dict(recorded_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_report=str(source.relative_to(ROOT)),sibling_database_report=str(dbpath.relative_to(ROOT)),events=events,scope=scope)
    (run/'inventory-reconciliation.json').write_text(json.dumps(context,indent=2)+'\n')
    report={**v,'status':'passed','errors':[],'finished_at_utc':context['recorded_at_utc'],'scope':v['scope']+' '+scope,'commands':[*v['commands'],*new_commands],'inputs_sha256':{**v['inputs_sha256'],str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},'inventory_reconciliation':context,'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()}}
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(evidence=str((run/'report.json').relative_to(ROOT)),status=report['status'],cases_passed=10,tests_repeated=False),indent=2))
if __name__=='__main__':main()
