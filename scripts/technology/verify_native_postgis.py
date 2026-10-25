#!/usr/bin/env python3
"""Serial native local PostGIS compatibility checks with exact-current resume."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
sys.path.insert(0,str(ROOT/'scripts/implementation'))
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from owned_process import run as owned_run,install_cancellation
from fixture_diagnostics import stage_event
from regress import current

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--resume',type=Path);args=parser.parse_args();prior=json.loads(args.resume.read_text()).get('reports',{}) if args.resume else {}
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P02/postgis-native-verification'/rid;out.mkdir(parents=True)
    paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'config/toolchain/stack-images.json',ROOT/'config/toolchain/postgis-native-arm64.json',ROOT/'deploy/compose.json']
    report=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),reports={},commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},scope='Current native ARM64 local-fixture PostGIS: image/archive identity, SQL/Martin, database/domain/authority/recovery, four selected existing Chromium editor journeys and lifecycle-owned CI/packaging. Historical AMD64 matrices retain their original scope. No active-volume migration, source/India, full original/device/production acceptance.')
    def write():
        report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    def emit(stage,event,**fields):
        if sinks:=stage_event(out,rid,stage,event,**fields):report.setdefault('logging_failures',[]).append(dict(stage=stage,event=event,sinks=sinks))
    jobs=[('image',['python3','scripts/dev/native_postgis.py','--restore','--check-archive']),('sql-martin',['python3','scripts/technology/run_postgis_probe.py','--local-native']),('database',['make','database-test']),('permissions',['make','permissions-test']),('controls',['make','controls-test']),('delivery',['python3','scripts/implementation/probe_delivery.py']),('session-recovery',['python3','scripts/implementation/probe_session_recovery.py']),('metadata',['make','metadata-test']),('saved-native',['make','saved-routes-test']),('road-browser',['python3','scripts/implementation/probe_roads.py','--native-bridge','evidence/P10/native-road-runs/20261023T020329.367850Z/results','--browser','--project','chromium-desktop','--grep','saved road section metadata|road metadata lost']),('area-browser',['python3','scripts/implementation/probe_metadata_browser.py','--project','chromium-desktop','--grep','arbitrary metadata|publisher approval']),('lifecycle',['make','lifecycle-test']),('packaging',['python3','scripts/implementation/probe_repository_hygiene.py'])]
    install_cancellation();write()
    try:
        for name,argv in jobs:
            if name in prior and current(ROOT/prior[name]):
                report['reports'][name]=prior[name];report['commands'].append(dict(name=name,kind='reuse_exact_current_inputs_artifacts_and_binaries',report=prior[name]));emit(name,'reused',report=prior[name])
                if name=='lifecycle':
                    ci=json.loads((ROOT/prior[name]).read_text())['ci_evidence']
                    if not current(ROOT/ci):raise ValueError('Reused lifecycle-owned CI not exact-current')
                    report['reports']['ci']=ci
                write();continue
            emit(name,'started');write();at=time.monotonic();p=owned_run(argv,cwd=ROOT,env=dict(os.environ,GOMAXPROCS='2'),timeout=1800,grace=45);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);report['commands'].append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at));emit(name,'completed',exit_code=p.returncode,elapsed_seconds=time.monotonic()-at)
            value=json.loads(p.stdout[p.stdout.rfind('\n{')+1:] if '\n{' in p.stdout else p.stdout[p.stdout.find('{'):]);rel=value['evidence'];rel=rel if rel.endswith('/report.json') else rel+'/report.json';report['reports'][name]=rel;write()
            if p.returncode:raise ValueError(name+' failed; retained first attempt')
            if not current(ROOT/rel):raise ValueError(name+' report is not exact-current')
            if name=='lifecycle':
                ci=json.loads((ROOT/rel).read_text())['ci_evidence']
                if not current(ROOT/ci):raise ValueError('Lifecycle-owned CI not exact-current')
                report['reports']['ci']=ci
            write();print(json.dumps(dict(completed=name,evidence=rel)),flush=True)
        if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):raise ValueError('Native verifier input drift')
        if report.get('logging_failures'):raise ValueError('Diagnostic sink failure; see logging_failures')
        report['status']='passed'
    except Exception as error:report['status']='failed';report['errors'].append(type(error).__name__+': '+str(error))
    report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();write();print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())
