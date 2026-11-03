#!/usr/bin/env python3
"""Rendered sign-in/MFA/sign-out using pinned browsers and actual owned Keycloak."""
from pathlib import Path
import argparse,datetime,hashlib,json,os,secrets,signal,socket,subprocess,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from identity_fixture import create
PROJECTS=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--project',action='append',choices=PROJECTS);parser.add_argument('--base',choices=['/','/maps-service/'],default='/');args=parser.parse_args()
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P05/identity-e2e'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P05/identity-e2e'/rid;ip,bp,ep=port(),port(),port();origin=f'https://127.0.0.1:{bp}'
    material=create(runtime,ip,origin,args.base);material.update(origin=origin,base=args.base);(runtime/'browser-fixture.json').write_text(json.dumps(material));(runtime/'browser-fixture.json').chmod(0o600)
    name='maps-oidc-ui-'+secrets.token_hex(5);pkg=ROOT/'tests/e2e';children=[];started=False
    # Raw failure traces can include synthetic protocol credentials. Retain them
    # privately, with exact hashes, rather than publishing them in ordinary logs.
    raw=runtime/'private-browser-evidence';raw.mkdir(mode=0o700)
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(raw),MAPS_IDENTITY_BROWSER_FIXTURE=str(runtime/'browser-fixture.json'))
    go=ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'
    files=[Path(__file__),ROOT/'scripts/implementation/identity_fixture.py',pkg/'identity.config.ts',pkg/'playwright.config.ts',pkg/'serve-identity.mjs',pkg/'package.json',pkg/'package-lock.json',*list((pkg/'identity').glob('*.ts')),ROOT/'config/identity/toolchain.json',ROOT/'go.mod',ROOT/'go.sum',*list((ROOT/'internal').rglob('*.go')),*list((ROOT/'cmd').rglob('*.go')),*[p for p in (ROOT/'apps/web/src').iterdir() if p.is_file()],*[ROOT/'apps/web'/p for p in ['package.json','package-lock.json','vite.config.ts','tsconfig.json','index.html']]]
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],selection=dict(projects=args.project or PROJECTS,base=args.base,kind='selective' if args.project else 'full_identity_inventory'),inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},scope='Actual rendered sign-in, provider password/OTP controls, clean callback location, server session, storage/cookies and rendered sign-out. Owned real Keycloak, Go edge and HTTPS proxy. Test TLS verification exception is fixture-only; physical devices, resource grants, deployment/source acceptance remain open.',production_ready=False)
    def redact(value):
        for secret in [material['password'],material['otp_secret'],material['admin_password'],*[u['otp_secret'] for group in material['browser_users'].values() for u in group.values()]]:value=value.replace(secret,'[REDACTED]')
        import re
        return re.sub(r'([?&](?:code|state|session_state)=)[^&\s\"<>]+',r'\1[REDACTED]',value)
    def call(tag,argv,cwd=ROOT,timeout=120,required=True,extra=None):
        try:p=subprocess.run([str(x) for x in argv],cwd=cwd,env=dict(env,**(extra or {})),capture_output=True,text=True,timeout=timeout);code=p.returncode;out=p.stdout;err=p.stderr
        except subprocess.TimeoutExpired:code=124;out='';err='Bounded command deadline exceeded; raw browser artifacts retained'
        (run/(tag+'.stdout')).write_text(redact(out));(run/(tag+'.stderr')).write_text(redact(err));report['commands'].append(dict(name=tag,argv=[str(x) for x in argv],exit_code=code))
        if code and required:raise RuntimeError(tag+' failed; evidence retained')
        return out,code
    def start(tag,argv,extra=None):
        log=(run/(tag+'.log')).open('w');p=subprocess.Popen([str(x) for x in argv],cwd=ROOT,env=dict(env,**(extra or {})),stdout=log,stderr=log,start_new_session=True);children.append((p,log));report['commands'].append(dict(name=tag,argv=[str(x) for x in argv],owned_pid=p.pid));return p
    try:
        cli=pkg/'node_modules/@playwright/test/cli.js';declared=json.loads((pkg/'package.json').read_text())['devDependencies']['@playwright/test'];installed=json.loads((pkg/'node_modules/@playwright/test/package.json').read_text())['version']
        if declared!=installed:raise RuntimeError('pinned E2E dependencies need npm ci')
        report['browser_package_version']=declared;report['browser_revisions']=json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text())
        call('toolchain-go',[go,'version']);call('toolchain-node',['node','--version']);call('toolchain-npm',['npm','--version'])
        call('build-edge',[go,'build','-trimpath','-buildvcs=false','-o',runtime/'maps-edge','./cmd/maps-edge'])
        call('web-build',['npm','exec','--','vite','build','--outDir',runtime/'web'],cwd=ROOT/'apps/web',extra={'MAPS_PUBLIC_BASE':args.base})
        call('fixture-cert',['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',runtime/'tls.key','-out',runtime/'tls.pem','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1'])
        image=json.loads((ROOT/'config/identity/toolchain.json').read_text())['keycloak_arm64'];report['provider_image']=image
        started=True;call('start-provider',['docker','run','--detach','--name',name,'--label','mapsservice.p05.run='+rid,'--platform','linux/arm64','--pull','never','--memory','768m','--memory-swap','768m','--cpus','2','--pids-limit','256','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env-file',runtime/'keycloak.env','--publish',f'127.0.0.1:{ip}:8080','--mount','type=bind,src='+str(runtime/'import')+',dst=/opt/keycloak/data/import,readonly',image,'start-dev','--import-realm','--hostname',f'http://127.0.0.1:{ip}','--http-access-log-enabled=false'],timeout=30)
        deadline=time.monotonic()+75
        while time.monotonic()<deadline:
            try:
                with urllib.request.urlopen(material['issuer']+'/.well-known/openid-configuration',timeout=1) as r:
                    if r.status==200:break
            except OSError:time.sleep(.3)
        else:raise RuntimeError('provider readiness deadline')
        edge=start('edge',[runtime/'maps-edge'],{'MAPS_LISTEN_ADDR':f'127.0.0.1:{ep}','MAPS_IDENTITY_CONFIG':str(runtime/'identity.json')})
        deadline=time.monotonic()+12
        while time.monotonic()<deadline:
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{ep}/healthz',timeout=.5) as r:
                    if r.status==200:break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('edge readiness deadline')
        ready=runtime/'proxy-ready.json';proxy=start('proxy',['node',pkg/'serve-identity.mjs',runtime/'web',ready,f'http://127.0.0.1:{ep}',args.base,str(bp),runtime/'tls.pem',runtime/'tls.key'])
        deadline=time.monotonic()+8
        while time.monotonic()<deadline:
            if ready.exists():break
            if proxy.poll() is not None:raise RuntimeError('owned proxy exited')
            time.sleep(.1)
        else:raise RuntimeError('proxy readiness deadline')
        report['build_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [runtime/'maps-edge',*[p for p in (runtime/'web').rglob('*') if p.is_file()]]}
        argv=['node',cli,'test','--config','identity.config.ts']
        for project in args.project or []:argv+=['--project',project]
        _,code=call('browser',argv,cwd=pkg,timeout=400,required=False)
        result=json.loads((raw/'playwright.json').read_text());report['stats']=result['stats']
        # JSON report is useful to reviewers but does not need raw secret-bearing
        # browser URLs/trace data. The original is immutable in private evidence.
        (run/'playwright-redacted.json').write_text(redact(json.dumps(result,indent=2)))
        if code or result['stats'].get('unexpected') or result['stats'].get('skipped') or result['stats'].get('expected')!=2*len(args.project or PROJECTS):raise RuntimeError('incomplete or failed browser inventory')
        report['status']='passed'
    except Exception as e:report['status']='failed';report['errors'].append(str(e))
    finally:
        for child,log in reversed(children):
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=7)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
            log.close()
        if started:
            call('provider-log',['docker','logs','--tail','80',name],required=False)
            owner,code=call('owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p05.run"}}',name],required=False)
            if not code and owner.strip()==rid:call('cleanup',['docker','rm','--force','--volumes',name],required=False)
            else:report['errors'].append('owner mismatch; retained provider')
        # The screenshot and redacted console/network attachment are public-safe.
        import shutil
        for p in raw.rglob('*.png'):
            dest=run/'screenshots'/p.relative_to(raw);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
        report['private_browser_artifacts_sha256']={str(p.relative_to(ROOT)):sha(p) for p in raw.rglob('*') if p.is_file()}
        if any(sha(ROOT/p)!=h for p,h in report['inputs_sha256'].items()):report['errors'].append('input drift during run')
        if report['errors']:report['status']='failed'
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()});(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],stats=report.get('stats'),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
