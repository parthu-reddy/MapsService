#!/usr/bin/env python3
"""Verify or restore the exact native ARM64 PostGIS image for local fixtures."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from owned_process import run as owned_run
from fixture_diagnostics import stage_event

def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--restore',action='store_true');parser.add_argument('--check-archive',action='store_true');args=parser.parse_args()
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P02/postgis-native-status'/rid;out.mkdir(parents=True)
    lock_path=ROOT/'config/toolchain/postgis-native-arm64.json';lock=json.loads(lock_path.read_text());pins=ROOT/'config/toolchain/stack-images.json';compose=ROOT/'deploy/compose.json'
    report=dict(status='running',commands=[],errors=[],scope='Local ARM64 fixture image/archive identity only; no active database/volume changes, production or feature acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),lock_path,pins,compose,ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/fixture_diagnostics.py']})
    def emit(stage,event,**fields):
        if sinks:=stage_event(out,rid,stage,event,**fields):report.setdefault('logging_failures',[]).append(dict(stage=stage,event=event,sinks=sinks))
    def call(name,argv):
        at=time.monotonic();emit(name,'started');p=owned_run(argv,cwd=ROOT,timeout=240);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);report['commands'].append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at));emit(name,'completed',exit_code=p.returncode,elapsed_seconds=time.monotonic()-at)
        if p.returncode:raise ValueError(name+' failed; see retained command output')
        return p.stdout.strip()
    try:
        if os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('Use the configured local Unix Docker context')
        if not call('local-endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).startswith('unix://'):raise ValueError('Local Unix Docker context required')
        engine=call('engine-platform',['docker','info','--format','{{.OSType}}/{{.Architecture}}']).replace('/aarch64','/arm64')
        if engine!=lock['platform']:raise ValueError('Native profile requires '+lock['platform']+'; observed '+engine)
        actual=json.loads(pins.read_text())
        if actual['postgis']!=lock['image'] or actual['postgis_platform']!=lock['platform']:raise ValueError('Default image/platform differs from native lock')
        if json.loads(compose.read_text())['services']['database']['platform']!=lock['platform']:raise ValueError('Compose default platform differs from native lock')
        if args.restore or args.check_archive:
            archive=(ROOT/lock['archive']).resolve();archive.relative_to((ROOT/'.tools').resolve());archive_at=time.monotonic();emit('archive-sha256','started')
            if sha(archive)!=lock['archive_sha256']:raise ValueError('Native archive hash mismatch; no image was loaded')
            report['archive_sha256']=lock['archive_sha256'];report['archive_bytes']=archive.stat().st_size;emit('archive-sha256','completed',elapsed_seconds=time.monotonic()-archive_at)
            if args.restore:call('restore-image',['docker','image','load','--input',str(archive)])
        observed=call('installed-image',['docker','image','inspect','--format','{{.Id}} {{.Os}}/{{.Architecture}}',lock['image']])
        if observed!=lock['image_id']+' '+lock['platform']:raise ValueError('Installed immutable image/architecture mismatch')
        report['image']=lock['image'];report['platform']=lock['platform'];report['status']='passed'
    except Exception as error:report['status']='failed';report['errors'].append(type(error).__name__+': '+str(error))
    if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):report['status']='failed';report['errors'].append('Native profile input drift')
    if report.get('logging_failures'):report['status']='failed';report['errors'].append('Diagnostic sink failure; see logging_failures')
    report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file()};report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
