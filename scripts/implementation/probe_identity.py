#!/usr/bin/env python3
"""Actual pinned Keycloak/BFF protocol integration; no product state injection journey."""
from pathlib import Path
import datetime,hashlib,json,os,secrets,socket,subprocess,time,urllib.request
from identity_fixture import create
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def main():
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P05/identity-runs'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P05/identity'/rid;ip,bp=port(),port();origin=f'https://127.0.0.1:{bp}'
    material=create(runtime,ip,origin);name='maps-oidc-'+secrets.token_hex(5);label='mapsservice.p05.run='+rid
    go=str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),MAPS_IDENTITY_FIXTURE=str(runtime/'fixture.json'))
    files=[Path(__file__),ROOT/'scripts/implementation/identity_fixture.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/identity/toolchain.json',*list((ROOT/'internal/identity').glob('*.go')),*list((ROOT/'internal/platform/httpapi').glob('*.go'))]
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},scope='Real digest-pinned Keycloak, pinned go-oidc/oauth2 and HTTPS BFF native protocol integration. Controlled server pending-state barriers are labelled native tests, not rendered journeys. No source admission, production IdP or resource authorisation.',production_ready=False)
    started=False
    def call(tag,args,timeout=120,required=True):
        begin=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:p=subprocess.run([str(a) for a in args],cwd=ROOT,env=env,capture_output=True,text=True,timeout=timeout);code=p.returncode;out=p.stdout;err=p.stderr
        except subprocess.TimeoutExpired:code=124;out='';err='Bounded command deadline exceeded'
        for secret in [material['password'],material['otp_secret'],material['admin_password']]:out=out.replace(secret,'[REDACTED]');err=err.replace(secret,'[REDACTED]')
        (run/(tag+'.stdout')).write_text(out);(run/(tag+'.stderr')).write_text(err)
        report['commands'].append(dict(name=tag,argv=[str(a) for a in args],started_at_utc=begin,exit_code=code))
        if code and required:raise RuntimeError(tag+' failed; retained output')
        return out,code
    try:
        call('unit',[go,'test','-race','-count=1','-json','./internal/identity'])
        pins=json.loads((ROOT/'config/identity/toolchain.json').read_text());image=pins['keycloak_arm64'];report['provider_image']=image
        call('provider-image',['docker','image','inspect','--format','{{.Id}}',image])
        before,_=call('resources-before',['docker','ps','--all','--quiet','--no-trunc'])
        started=True
        call('start-provider',['docker','run','--detach','--name',name,'--label',label,'--platform','linux/arm64','--pull','never','--memory','768m','--memory-swap','768m','--cpus','2','--pids-limit','256','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env-file',str(runtime/'keycloak.env'),'--publish',f'127.0.0.1:{ip}:8080','--mount','type=bind,src='+str(runtime/'import')+',dst=/opt/keycloak/data/import,readonly',image,'start-dev','--import-realm','--hostname',f'http://127.0.0.1:{ip}','--http-access-log-enabled=false'],timeout=30)
        deadline=time.monotonic()+75
        while time.monotonic()<deadline:
            try:
                with urllib.request.urlopen(material['issuer']+'/.well-known/openid-configuration',timeout=1) as r:
                    if r.status==200:report['discovery_sha256']=hashlib.sha256(r.read()).hexdigest();break
            except OSError:time.sleep(.3)
        else:raise RuntimeError('provider readiness exceeded 75 seconds')
        call('native',[go,'test','-race','-tags','integration','-run','^TestNativeOIDC$','-count=1','-v','./internal/identity','-timeout','120s'],timeout=135)
        report['cases_passed']=[line.split('TestNativeOIDC/')[1].split(' (')[0] for line in (run/'native.stdout').read_text().splitlines() if line.startswith('    --- PASS: TestNativeOIDC/')]
        call('provider-resources',['docker','inspect','--format','{{json .HostConfig}}',name])
        call('provider-stats',['docker','stats','--no-stream','--format','{{json .}}',name])
        after,_=call('resources-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise RuntimeError('unrelated resource disappeared')
        report['status']='passed'
    except Exception as e:report['status']='failed';report['errors'].append(str(e))
    finally:
        if started:
            call('provider-log',['docker','logs','--tail','120',name],required=False)
            owner,code=call('owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p05.run"}}',name],required=False)
            if not code and owner.strip()==rid:call('cleanup',['docker','rm','--force','--volumes',name],required=False)
            else:report['errors'].append('owner mismatch; provider retained')
        if any(sha(ROOT/p)!=h for p,h in report['inputs_sha256'].items()):report['errors'].append('input drift during run')
        if report['errors']:report['status']='failed'
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),private_fixture_sha256={p.name:sha(p) for p in runtime.iterdir() if p.is_file()},artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],cases_passed=report.get('cases_passed'),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
