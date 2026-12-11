#!/usr/bin/env python3
"""Run the isolated foundation UI inventory using the existing pinned E2E stack."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,signal,socket,subprocess,sys,time,urllib.request

ROOT=Path(__file__).resolve().parents[2]
PROJECTS=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',action='append',choices=PROJECTS)
    parser.add_argument('--grep',help='Selective retry; preserved separately from a fresh full inventory')
    args=parser.parse_args()
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P03/foundation-e2e'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/e2e-foundation'/rid;runtime.mkdir(parents=True)
    pkg=ROOT/'tests/e2e';commands=[];errors=[];children=[]
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',
             GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),
             PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),
             npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(run))
    files=[Path(__file__),ROOT/'tests/e2e/foundation.config.ts',ROOT/'tests/e2e/playwright.config.ts',ROOT/'tests/e2e/serve-foundation.mjs',
           *list((pkg/'foundation').glob('*.ts')),ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/toolchain/foundation.json',
           *list((ROOT/'internal').rglob('*.go')),*list((ROOT/'cmd').rglob('*.go')),
           *[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()],
           *[ROOT/'apps/web'/p for p in ['package.json','package-lock.json','vite.config.ts','tsconfig.json','index.html','labouffe-ui.pin.json','.npmrc']],
           pkg/'package.json',pkg/'package-lock.json']
    inputs={str(p.relative_to(ROOT)):sha(p) for p in files}
    report=dict(run_id=rid,started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=commands,errors=errors,
                selection=dict(projects=args.project or PROJECTS,grep=args.grep,kind='selective' if args.project or args.grep else 'full_foundation_inventory'),
                scope='Rendered foundation client against owned real Go edge at root and /maps-service/. Explicit synthetic HTTP faults test recovery using rendered retry. No application state injection, map/source/identity or physical-device acceptance.',production_ready=False)
    def call(name,argv,cwd=ROOT,timeout=120,required=True,extra=None):
        with (run/(name+'.stdout')).open('w') as out,(run/(name+'.stderr')).open('w') as err:
            p=subprocess.Popen([str(x) for x in argv],cwd=cwd,env=dict(env,**(extra or {})),stdout=out,stderr=err,start_new_session=True)
            row=dict(name=name,argv=[str(x) for x in argv],cwd=str(cwd),started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());commands.append(row)
            try:code=p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGTERM)
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
                code=124
            row['exit_code']=code
        if code and required:raise RuntimeError(name+' failed; retained stdout/stderr')
        return code
    def start(name,argv,extra=None):
        log=(run/(name+'.log')).open('w')
        p=subprocess.Popen([str(x) for x in argv],cwd=ROOT,env=dict(env,**(extra or {})),stdout=log,stderr=log,start_new_session=True)
        children.append((p,log));commands.append(dict(name=name,argv=[str(x) for x in argv],owned_pid=p.pid))
        return p
    try:
        go=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
        call('go-version',[go,'version']);call('node-version',['node','--version']);call('npm-version',['npm','--version'])
        expected={'go-version':'go1.27.5','node-version':'v24.16.0','npm-version':'11.13.0'}
        if any(v not in (run/(k+'.stdout')).read_text().split() for k,v in expected.items()):raise ValueError('Toolchain differs from foundation pins')
        declared=json.loads((pkg/'package.json').read_text())['devDependencies']['@playwright/test']
        installed=pkg/'node_modules/@playwright/test/package.json'
        if not installed.exists() or json.loads(installed.read_text())['version']!=declared:
            call('locked-browser-install',['npm','--prefix',pkg,'ci','--ignore-scripts','--no-audit','--no-fund'])
        cli=pkg/'node_modules/@playwright/test/cli.js'
        engines=sorted({p.split('-')[0] for p in args.project}) if args.project else ['chromium','firefox','webkit']
        call('browser-install',['node',cli,'install',*engines],timeout=240)
        report['browser_package_version']=declared
        report['browser_revisions']=json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text())
        call('labouffe-ui-build',[sys.executable,ROOT/'scripts/dev/labouffe_ui.py','build'],timeout=900)
        call('web-locked-install',['npm','--prefix','apps/web','ci','--ignore-scripts','--no-audit','--no-fund'])
        edge=runtime/'maps-edge';call('edge-build',[go,'build','-trimpath','-buildvcs=false','-o',edge,'./cmd/maps-edge'])
        with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
        upstream='http://127.0.0.1:'+str(port);child=start('edge',[edge],{'MAPS_LISTEN_ADDR':'127.0.0.1:'+str(port)})
        for _ in range(100):
            if child.poll() is not None:raise RuntimeError('Owned edge failed to start')
            try:
                with urllib.request.urlopen(upstream+'/healthz',timeout=.5) as response:
                    if response.status==200:break
            except OSError:time.sleep(.05)
        else:raise RuntimeError('Owned edge readiness deadline exceeded')
        origins=[];assets={}
        for index,base in enumerate(['/','/maps-service/']):
            out=runtime/('web-'+str(index))
            call('web-build-'+str(index),['npm','exec','--','vite','build','--outDir',out],cwd=ROOT/'apps/web',extra={'MAPS_PUBLIC_BASE':base})
            assets.update({str(p.relative_to(ROOT)):sha(p) for p in out.rglob('*') if p.is_file()})
            ready=runtime/('ready-'+str(index)+'.json')
            child=start('proxy-'+str(index),['node',pkg/'serve-foundation.mjs',out,ready,upstream,base])
            for _ in range(100):
                if ready.exists():origins.append({k:v for k,v in json.loads(ready.read_text()).items() if k in ['origin','base']});break
                if child.poll() is not None:raise RuntimeError('Owned UI server exited')
                time.sleep(.05)
            else:raise RuntimeError('UI readiness deadline exceeded')
        env['MAPS_FOUNDATION_ORIGINS']=json.dumps(origins);report['fixture_origins']=origins
        report['build_sha256']={**assets,str(edge.relative_to(ROOT)):sha(edge)}
        argv=['node',cli,'test','--config','foundation.config.ts']
        for project in args.project or []:argv+=['--project',project]
        if args.grep:argv+=['--grep',args.grep]
        code=call('browser-tests',argv,cwd=pkg,timeout=930,required=False)
        result=json.loads((run/'playwright.json').read_text()) if (run/'playwright.json').exists() else None
        if result is None:raise RuntimeError('Missing actual Playwright results')
        report['stats']=result['stats']
        if code or result['stats'].get('expected',0)==0 or result['stats'].get('unexpected',0) or result['stats'].get('skipped',0):
            raise RuntimeError('Browser inventory failed or incomplete; first attempt retained')
        report['outcome']='passed_foundation_browser_e2e'
    except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed_setup_or_browser_e2e'
    finally:
        for child,log in reversed(children):
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=8)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
            log.close()
        for name,digest in inputs.items():
            if sha(ROOT/name)!=digest:errors.append('Input changed during run: '+name)
        if errors:report['outcome']='failed_setup_or_browser_e2e'
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs_sha256=inputs,
                      artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),outcome=report['outcome'],stats=report.get('stats'),errors=errors),indent=2))
    return bool(errors)
if __name__=='__main__':raise SystemExit(main())
