#!/usr/bin/env python3
"""Verify the approved compact source/PIN candidate using isolated app listeners.

Existing native maps/routing/regional geocoder are reused read-only. Only this
runner's app process is stopped; current serving configuration stays untouched.
"""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,signal,socket,subprocess,sys,time,urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run,install_cancellation

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--continuation',type=Path,required=True)
    ap.add_argument('--geometry-config',type=Path,help='Separately reviewed original postal geometry configuration')
    ap.add_argument('--grep',help='Explicit affected browser selection, passed to both inventory and execution')
    a=ap.parse_args();install_cancellation();out=a.continuation.resolve();out.relative_to(ROOT/'evidence/acceptance/maps93')
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');receipt=out/('isolated-workspace-'+rid);receipt.mkdir()
    runtime=ROOT/'.tools/regional/compact-verification'/rid;runtime.mkdir(parents=True)
    report={'status':'running','operation':'compact_workspace_verification','run_id':rid,'commands':[],'production_ready':False,'active_workspace_changed':False}
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/regional/verify.py',out/'places-config.json',out/'directory-config.json',*[p for folder in ['internal','cmd','apps/web/src','tests/e2e/regional'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ['.go','.ts','.tsx','.css']]]}
    at=time.monotonic();child=None;log=None
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly',GOMAXPROCS='2',npm_config_cache=str(ROOT/'.tools/npm-cache'))
    def save():
        report['elapsed_seconds']=time.monotonic()-at
        report['artifacts_sha256']={str(p.relative_to(receipt)):sha(p) for p in receipt.rglob('*') if p.is_file() and p.name!='report.json'}
        (receipt/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    def command(stage,argv,timeout=120):
        start=time.monotonic();p=run([str(v) for v in argv],cwd=ROOT,env=env,timeout=timeout,grace=8);n=len(report['commands']);(receipt/f'{n}.stdout').write_text(p.stdout);(receipt/f'{n}.stderr').write_text(p.stderr)
        report['commands'].append({'stage':stage,'argv':[str(v) for v in argv],'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-start});save()
        print(json.dumps({'operation':report['operation'],'run_id':rid,'stage':stage,'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-at}),flush=True)
        if p.returncode:raise ValueError(stage+'_failed')
        return p
    try:
        source=ROOT/'.tools/regional/functional-map/config.json';before=sha(source)
        config=json.loads(source.read_text());config.update(listen='127.0.0.1:8850',public_url='http://127.0.0.1:8850/',web_directory=str(runtime/'web'))
        config['country']['public_url']='http://127.0.0.1:8850/'
        config['regional']['places']=json.loads((out/'places-config.json').read_text())
        config['regional']['postal_directory']=json.loads((out/'directory-config.json').read_text())
        if a.geometry_config:config['regional']['postal_geometry']=json.loads(a.geometry_config.read_text())
        if config['regional'].get('country_search'):raise ValueError('separate_country_geocoder_already_configured')
        for port in (8850,8860):
            with socket.socket() as sock:sock.bind(('127.0.0.1',port))
        command('compile_candidate',[ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go','build','-o',runtime/'maps-release','./cmd/maps-release'])
        command('build_root_web',['npm','--prefix','apps/web','run','build','--','--outDir',runtime/'web'])
        path=runtime/'config.json';path.write_text(json.dumps(config,indent=2)+'\n')
        log=(receipt/'application.log').open('wb');child=subprocess.Popen([str(runtime/'maps-release')],cwd=ROOT,env=dict(env,MAPS_RELEASE_CONFIG=str(path)),stdout=log,stderr=log,start_new_session=True)
        deadline=time.monotonic()+30
        while True:
            if child.poll() is not None:raise ValueError('candidate_startup_failed')
            try:
                with urllib.request.urlopen('http://127.0.0.1:8850/readyz',timeout=2) as response:
                    if response.status==204:break
            except OSError:pass
            if time.monotonic()>deadline:raise ValueError('candidate_readiness_deadline')
            time.sleep(.2)
        selection=['--grep',a.grep] if a.grep else []
        result=command('browser_matrix',['python3','scripts/regional/verify.py','--stage','browser-root','--stage','browser-subpath','--runtime-config',path,'--browser-port','8850','--application-binary',runtime/'maps-release',*selection],500)
        report['browser_output']=result.stdout
        if sha(source)!=before:raise ValueError('active_configuration_changed')
        report.update(status='passed',candidate_config=str(path.relative_to(ROOT)),candidate_config_sha256=sha(path),application_sha256=sha(runtime/'maps-release'),active_config_sha256=before)
    except BaseException as error:
        report.update(status='failed',error_kind=str(error) if isinstance(error,ValueError) else type(error).__name__)
    finally:
        if child is not None:
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=8)
            except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
        if log:log.close()
        report['owned_candidate_stopped']=child is None or child.poll() is not None;save()
    print(json.dumps({'status':report['status'],'report':str((receipt/'report.json').relative_to(ROOT))}),flush=True)
    return report['status']!='passed'

if __name__=='__main__':raise SystemExit(main())
