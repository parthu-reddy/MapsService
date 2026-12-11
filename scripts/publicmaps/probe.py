#!/usr/bin/env python3
"""Owned native P06-W02 HTTPS/Martin/PostGIS protocol inventory, zero retries."""
from pathlib import Path
import base64
import datetime as dt
import gzip
import hashlib
import http.client
import json
import os
import secrets
import shutil
import argparse
import socket
import ssl
import subprocess
import sys
import time

from pack import pack

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--archive-report',type=Path);options=parser.parse_args()
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P06/hosting-runs'/stamp;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P06/hosting'/stamp;runtime.mkdir(parents=True,mode=0o700)
    private=runtime/'private';private.mkdir(mode=0o700)
    project='maps-public-'+secrets.token_hex(5);label='mapsservice.p06.run='+stamp
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    passwords={n:secrets.token_hex(32) for n in ['operator','martin']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p=2',GOMAXPROCS='2')
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    report=dict(status='failed',started_at_utc=now(),commands=[],http=[],errors=[],cases_passed=[],production_ready=False,
        scope='Tiny synthetic public hosting native integration: actual Go, Martin, PostgreSQL/PostGIS and trusted local HTTPS. No rendered journey, actual-source admission, active release, full scenario or production acceptance.')
    inputs=[Path(__file__),ROOT/'scripts/publicmaps/pack.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'pipelines/basemap/schema.v1.json',
        *list((ROOT/'internal/publicmaps').glob('*.go')),*list((ROOT/'cmd/maps-public').glob('*.go')),*[p for p in (ROOT/'internal/platform/database').rglob('*') if p.is_file()],*list((ROOT/'deploy/publicmaps').glob('*'))]
    inputs += [ROOT/'scripts/dev/owned_process.py']
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./internal/publicmaps','./cmd/maps-public','./cmd/maps-probe'],report)
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for p in inputs:
        snapshot=run/'sources'/(str(p.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(p.read_bytes())
    install_cancellation()
    report['originals_sha256']={n:sha(ROOT/n) for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    composepath=run/'compose.json';base=['docker','compose','--project-name',project,'--file',str(composepath),'--env-file',str(runtime/'compose.env')]
    created=False
    def call(name,argv,success=True,timeout=120,extra=None):
        at=now()
        try:
            p=owned_run(argv,cwd=ROOT,env={**env,**(extra or {})},timeout=timeout,grace=10);code,out,err=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as e:code,out,err=124,e.stdout or '', 'bounded command timeout';out=out.decode(errors='replace') if isinstance(out,bytes) else out
        for password in passwords.values():out=out.replace(password,'[REDACTED]');err=err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        report['commands'].append(dict(name=name,argv=argv,exit_code=code,expected_exit='zero' if success else 'nonzero',started_at_utc=at,finished_at_utc=now()))
        if (code==0)!=success:raise ValueError(name+' unexpected exit; retained logs')
        return out
    counter=0
    context=None
    def request(name,path,headers=None,status=200,method='GET',trusted=True):
        nonlocal counter
        counter+=1;conn=http.client.HTTPSConnection('localhost',port,timeout=8,context=context if trusted else ssl.create_default_context())
        try:
            conn.request(method,path,headers=headers or {});r=conn.getresponse();data=r.read(8*1024*1024+1);hdr={k.lower():v for k,v in r.getheaders()};actual=r.status
        finally:conn.close()
        if len(data)>8*1024*1024:raise ValueError('HTTP response budget')
        filename=f'http-{counter:03d}-{name}.bin';(run/filename).write_bytes(data)
        report['http'].append(dict(name=name,method=method,path=path,request_headers=headers or {},status=actual,headers=hdr,body=filename,sha256=sha(run/filename)))
        if actual!=status:raise ValueError(f'{name} HTTP {actual} expected {status}')
        return data,hdr
    try:
        endpoint=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):raise ValueError('local Docker required')
        before=call('existing-resources',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/publicmaps'])
        for name,pkg,args in [('maps-public','./cmd/maps-public',['build','-trimpath','-buildvcs=false']),('maps-probe','./cmd/maps-probe',['build','-trimpath','-buildvcs=false']),('public.test','./internal/publicmaps',['test','-tags','integration','-c'])]:
            call('build-'+name,[go,*args,'-o',str(runtime/name),pkg],extra=dict(CGO_ENABLED='0',GOOS='linux',GOARCH='arm64'))
        report['binary_sha256']={n:sha(runtime/n) for n in ['maps-public','public.test']}
        reference=options.archive_report.resolve() if options.archive_report else ROOT/'evidence/P06/archive-runs/20261020T044240.680458Z/build-a/report.json'
        reference.relative_to(ROOT/'evidence/P06/archive-runs');r=json.loads(reference.read_text())
        archive=reference.parent/'archive/basemap.mbtiles'
        if r['status']!='passed' or sha(archive)!=r['archive']['sha256']:raise ValueError('unverified W01 archive')
        for p,h in r['inputs_sha256'].items():
            if sha(ROOT/p)!=h:raise ValueError('stale W01 input '+p)
        report['inputs_sha256'][str(reference.relative_to(ROOT))]=sha(reference);report['inputs_sha256'][str(archive.relative_to(ROOT))]=sha(archive)
        snapshot=runtime/'snapshot';revision,tiles=pack(archive,ROOT/'pipelines/basemap/schema.v1.json',snapshot)
        report.update(revision=revision,snapshot_sha256={p.name:sha(p) for p in snapshot.iterdir()},archive_reference=str(reference.relative_to(ROOT)))
        evidence_snapshot=run/'snapshot';evidence_snapshot.mkdir()
        for p in snapshot.iterdir():shutil.copyfile(p,evidence_snapshot/p.name)
        for n in ['operator','martin']:
            user='maps_bootstrap' if n=='operator' else 'fixture_martin'
            (private/(n+'_dsn')).write_text(f'postgres://{user}:{passwords[n]}@database:5432/maps?sslmode=disable\n')
            (private/(n+'_dsn')).chmod(0o400)
        (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
        (private/'martin.env').write_text('MAPS_MARTIN_DSN='+(private/'martin_dsn').read_text());(private/'martin.env').chmod(0o600)
        public=dict(directory='/snapshot',public_url=f'https://localhost:{port}/maps/',martin_url='http://martin:3000',live_fixtures=True)
        (runtime/'public.json').write_text(json.dumps(public));(run/'public.json').write_text(json.dumps(public))
        (runtime/'Caddyfile').write_text('{\n admin off\n auto_https disable_redirects\n skip_install_trust\n servers {\n strict_sni_host on\n }\n}\nhttps://localhost:8443 {\n tls internal\n header X-Content-Type-Options nosniff\n handle /maps/public/* {\n reverse_proxy public:8792\n }\n handle {\n respond 404\n }\n}\n')
        shutil.copyfile(runtime/'Caddyfile',run/'Caddyfile')
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text());native=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']
        compose=json.loads((ROOT/'deploy/compose.json').read_text());db=compose['services']['database'];db['labels']={'mapsservice.p06.run':stamp}
        hard=dict(read_only=True,mem_limit='256m',cpus=1,pids_limit=96,security_opt=['no-new-privileges:true'],cap_drop=['ALL'],labels={'mapsservice.p06.run':stamp})
        compose=dict(services=dict(database=db,
            martin={**hard,'image':native['martin']['platforms']['linux/arm64'],'platform':'linux/arm64','networks':['data','app'],'env_file':[str(private/'martin.env')],'volumes':[str(ROOT/'deploy/publicmaps/martin.yaml')+':/config.yaml:ro',str(snapshot)+':/snapshot:ro',str(runtime/'maps-probe')+':/maps-probe:ro'],'command':['--config','/config.yaml'],'healthcheck':{'test':['CMD','/maps-probe','http://127.0.0.1:3000/health'],'interval':'1s','timeout':'3s','retries':15}},
            public={**hard,'image':native['valhalla']['platforms']['linux/arm64'],'platform':'linux/arm64','networks':['app'],'entrypoint':['/maps-public'],'environment':{'MAPS_PUBLIC_CONFIG':'/config.json','MAPS_LISTEN_ADDR':'0.0.0.0:8792'},'volumes':[str(runtime/'maps-public')+':/maps-public:ro',str(runtime/'public.json')+':/config.json:ro',str(snapshot)+':/snapshot:ro']},
            gateway={**hard,'cap_add':['NET_BIND_SERVICE'],'image':pins['gateway'],'platform':'linux/arm64','networks':['ingress','app'],'ports':[f'127.0.0.1:{port}:8443'],'volumes':[str(runtime/'Caddyfile')+':/etc/caddy/Caddyfile:ro'],'tmpfs':['/data:rw,size=16m','/config:rw,size=16m']}),
            networks={n:{'internal':n!='ingress','labels':{'mapsservice.p06.run':stamp}} for n in ['data','app','ingress']},
            volumes={'database':{'labels':{'mapsservice.p06.run':stamp}}},secrets={'database_password':{'file':str(private/'database_password')}})
        composepath.write_text(json.dumps(compose,indent=2)+'\n');(runtime/'compose.env').write_text('MAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        report['image_pins']=dict(postgis=pins['postgis'],gateway=pins['gateway'],martin=native['martin']['platforms']['linux/arm64'],client=native['valhalla']['platforms']['linux/arm64'])
        created=True;call('start-database',base+['up','--detach','--wait','--wait-timeout','60','database'],timeout=80)
        call('native-sql',['docker','run','--rm','--label',label,'--network',project+'_data','--platform','linux/arm64','--read-only','--memory','128m','--cpus','1','--pids-limit','64','--cap-drop','ALL','--security-opt','no-new-privileges','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(runtime/'public.test')+',dst=/public.test,readonly',native['valhalla']['platforms']['linux/arm64'],'/public.test','-test.v','-test.run','^TestNativePublicMapSQL$','-test.timeout','40s'],timeout=50)
        expected=['ReadOnlyPublicFunctionAndPrivateDenial','PreparedPlanReadsNewCommittedRevision','DynamicArgumentAndFeatureLimits']
        if any('--- PASS: TestNativePublicMapSQL/'+n+' (' not in (run/'native-sql.stdout').read_text() for n in expected):raise ValueError('SQL inventory incomplete')
        report['cases_passed'].extend(expected)
        call('martin-version',['docker','run','--rm','--network','none',native['martin']['platforms']['linux/arm64'],'--version'])
        call('martin-help',['docker','run','--rm','--network','none',native['martin']['platforms']['linux/arm64'],'--help'])
        call('start-martin',base+['up','--detach','--wait','--wait-timeout','25','martin'])
        call('native-martin',['docker','run','--rm','--label',label,'--network',project+'_app','--platform','linux/arm64','--read-only','--memory','128m','--cpus','1','--pids-limit','64','--cap-drop','ALL','--security-opt','no-new-privileges','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(snapshot)+',dst=/snapshot,readonly','--mount','type=bind,src='+str(runtime/'public.test')+',dst=/public.test,readonly',native['valhalla']['platforms']['linux/arm64'],'/public.test','-test.v','-test.run','^TestNativeMartinPublicCatalogue$','-test.timeout','25s'],timeout=35)
        report['cases_passed'].append('ExplicitMartinCatalogueAndIndependentPMTilesXYZReader')
        call('start-hosting',base+['up','--detach','public','gateway'])
        # Startup waiting is bounded readiness polling, never a test retry.
        ready=False
        for i in range(60):
            try:
                conn=http.client.HTTPSConnection('localhost',port,timeout=1,context=ssl._create_unverified_context());conn.request('GET',f'/maps/public/{revision}/schema.json');resp=conn.getresponse();ready=resp.status==200;resp.read();conn.close()
                if ready:break
            except OSError:pass
            time.sleep(.25)
        if not ready:raise ValueError('public HTTPS startup failed')
        ca=call('read-local-ca',base+['exec','--no-TTY','gateway','cat','/data/caddy/pki/authorities/local/root.crt'])
        (run/'local-root.crt').write_text(ca)
        context=ssl.create_default_context(cafile=str(run/'local-root.crt'))
        try:request('untrusted-ca','/',trusted=False,status=404)
        except ssl.SSLCertVerificationError:report['untrusted_ca_rejected']=True
        else:raise ValueError('untrusted CA accepted')
        prefix='/maps/public/'+revision+'/'
        tj,headers=request('tilejson',prefix+'basemap.json');tj=json.loads(tj)
        if tj['scheme']!='xyz' or tj['tiles']!=[f'https://localhost:{port}'+prefix+'tiles/{z}/{x}/{y}.mvt'] or {x['id'] for x in tj['vector_layers']}!=set(json.loads((ROOT/'pipelines/basemap/schema.v1.json').read_text())['layers']):raise ValueError('TileJSON/schema/public URL mismatch')
        request('conditional-match',prefix+'basemap.json',{'If-None-Match':headers['etag']},304)
        request('conditional-miss',prefix+'basemap.json',{'If-None-Match':'"different"'})
        report['cases_passed'].append('TrustedTLSVersionedTileJSONSchemaAndConditional')
        raw_archive=(snapshot/'basemap.pmtiles').read_bytes();full,ah=request('archive-full',prefix+'basemap.pmtiles',{'Accept-Encoding':'gzip'})
        if full!=raw_archive or 'content-encoding' in ah or ah.get('accept-ranges')!='bytes':raise ValueError('archive identity')
        for index,(start,end,rangevalue) in enumerate([(0,126,'bytes=0-126'),(len(full)//2,len(full)//2+31,f'bytes={len(full)//2}-{len(full)//2+31}'),(len(full)-17,len(full)-1,'bytes=-17'),(len(full)-9,len(full)-1,f'bytes={len(full)-9}-')]):
            body,h=request('range-'+str(index),prefix+'basemap.pmtiles',{'Range':rangevalue,'Origin':'https://independent.example','Accept-Encoding':'gzip'},206)
            if body!=full[start:end+1] or h['content-range']!=f'bytes {start}-{end}/{len(full)}' or h['etag']!=ah['etag'] or 'content-encoding'in h or int(h['content-length'])!=len(body):raise ValueError('exact byte range mismatch')
        for n,bad in enumerate([f'bytes={len(full)}-','nonsense','bytes=0-1,3-4','bytes=-0','bytes=9-2']):
            _,h=request('bad-range-'+str(n),prefix+'basemap.pmtiles',{'Range':bad},416)
            if h.get('content-range')!=f'bytes */{len(full)}':raise ValueError('range error total')
        request('if-range-miss',prefix+'basemap.pmtiles',{'Range':'bytes=0-7','If-Range':'"different"'})
        request('if-range-match',prefix+'basemap.pmtiles',{'Range':'bytes=0-7','If-Range':ah['etag']},206)
        request('head',prefix+'basemap.pmtiles',method='HEAD')
        report['cases_passed'].append('ExactPMTilesRangesAndNegativeConditionalContract')
        decoded=[]
        for i,(z,x,y,compressed) in enumerate(tiles):
            plain=gzip.decompress(compressed);body,h=request('xyz-'+str(i),prefix+f'tiles/{z}/{x}/{y}.mvt',{'Accept-Encoding':'identity'})
            if body!=plain or h.get('content-type')!='application/vnd.mapbox-vector-tile' or h.get('vary')!='Accept-Encoding':raise ValueError('XYZ/TMS tile mismatch')
            decoded.append(dict(z=z,x=x,y=y,base64=base64.b64encode(body).decode()))
        (run/'served-tiles.json').write_text(json.dumps(decoded))
        call('decode-served',['node','scripts/basemap/decode.mjs',str(run/'served-tiles.json'),'pipelines/basemap/schema.v1.json','128'])
        z,x,y,compressed=tiles[-1];tilepath=prefix+f'tiles/{z}/{x}/{y}.mvt';plain=gzip.decompress(compressed)
        gz,gh=request('gzip',tilepath,{'Accept-Encoding':'gzip'});identity,ih=request('identity',tilepath,{'Accept-Encoding':'identity'})
        if gzip.decompress(gz)!=plain or identity!=plain or gh['content-encoding']!='gzip' or gh['etag']==ih['etag']:raise ValueError('encoding identity/ETag')
        request('gzip-not-identity-304',tilepath,{'Accept-Encoding':'identity','If-None-Match':gh['etag']})
        request('gzip-304',tilepath,{'Accept-Encoding':'gzip','If-None-Match':gh['etag']},304)
        request('not-acceptable',tilepath,{'Accept-Encoding':'gzip;q=0,identity;q=0'},406)
        empty,_=request('valid-empty',prefix+'tiles/14/0/0.mvt')
        if empty:raise ValueError('empty policy')
        report['cases_passed'].append('EveryXYZTileDecodedEmptyPolicyAndSingleGzipVariants')
        for n,path in enumerate(['/catalog','/maps/catalog','/maps/public/catalog',prefix+'catalog',prefix+'private_canary/0/0/0',prefix+'tiles/15/0/0.mvt',prefix+'tiles/1/2/0.mvt',prefix+'schema.json?source=private']):
            b,h=request('private-probe-'+str(n),path,status=404)
            if b'PRIVATE_SOURCE_CANARY' in b or b'postgres' in b or 'access-control-allow-credentials' in h:raise ValueError('private catalogue leakage')
        _,h=request('public-preflight',prefix+'basemap.pmtiles',{'Origin':'https://independent.example','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'range,if-none-match'},204,'OPTIONS')
        if h.get('access-control-allow-origin')!='*' or 'access-control-allow-credentials'in h:raise ValueError('public CORS')
        request('credential-preflight',prefix+'basemap.pmtiles',{'Origin':'https://hostile.example','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'authorization'},403,'OPTIONS')
        request('write-denial',prefix+'schema.json',status=405,method='POST')
        report['cases_passed'].append('PublicOnlyRoutesCORSAndPrivateCanaryDenial')
        live='/maps/public/live/fixtures/2/14/11723/7596.mvt';b,h=request('live-revision-two',live)
        if not b or h.get('cache-control')!='no-store':raise ValueError('dynamic public response')
        old,_=request('live-old-revision','/maps/public/live/fixtures/1/14/11723/7596.mvt')
        if old:raise ValueError('old dynamic revision')
        report['cases_passed'].append('ActualMartinSQLFunctionRevisionAndNoStore')
        call('stop-martin',base+['stop','--timeout','3','martin'])
        request('live-outage',live,status=503)
        retained,_=request('snapshot-during-outage',prefix+'basemap.pmtiles')
        if retained!=full:raise ValueError('snapshot mutated during outage')
        corrupt=runtime/'corrupt';shutil.copytree(snapshot,corrupt);(corrupt/'basemap.pmtiles').write_bytes(b'corrupt')
        badconfig={**public,'directory':str(corrupt),'public_url':'http://localhost/maps/','martin_url':'http://127.0.0.1:1'};(runtime/'bad.json').write_text(json.dumps(badconfig))
        # Use native host build solely for startup failure before any listener.
        call('build-local',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-public-local'),'./cmd/maps-public'])
        call('corrupt-startup',[str(runtime/'maps-public-local')],success=False,extra={'MAPS_PUBLIC_CONFIG':str(runtime/'bad.json')})
        request('old-snapshot-after-corruption',prefix+'schema.json')
        # Explicitly reselect the unchanged prior manifest after the failed
        # candidate; startup must revalidate every native tile before serving.
        call('restore-prior-martin',base+['up','--detach','--wait','--wait-timeout','25','martin'])
        call('restore-prior-public',base+['restart','--timeout','3','public'])
        restored=False
        for _ in range(60):
            try:
                conn=http.client.HTTPSConnection('localhost',port,timeout=1,context=context);conn.request('GET',prefix+'schema.json');response=conn.getresponse();restored=response.status==200;response.read();conn.close()
                if restored:break
            except OSError:pass
            time.sleep(.25)
        if not restored:raise ValueError('prior_manifest_recovery_deadline')
        recovered,_=request('archive-after-prior-manifest-restart',prefix+'basemap.pmtiles')
        if recovered!=full:raise ValueError('prior_manifest_archive_changed')
        report['prior_manifest_recovery']={'manifest_sha256':sha(snapshot/'manifest.json'),'archive_sha256':hashlib.sha256(recovered).hexdigest(),'failed_candidate_admitted':False,'original_revision':revision}
        report['cases_passed'].append('OutageAndCorruptCandidatePreserveVerifiedSnapshot')
        if report['originals_sha256']!={n:sha(ROOT/n) for n in report['originals_sha256']}:raise ValueError('originals changed')
        if any(sha(ROOT/p)!=h for p,h in report['inputs_sha256'].items()):raise ValueError('input changed during run')
    except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
    finally:
        if created:
            try:
                call('owned-logs',base+['logs','--no-color','--tail','100'])
                call('cleanup-owned-compose',base+['down','--volumes','--timeout','3'],timeout=45)
                after=call('resources-after',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
                if not set(before).issubset(after):report['errors'].append('unrelated resources missing')
            except Exception as e:report['errors'].append('cleanup: '+str(e))
        report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=now(),artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),cases=report['cases_passed'],errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())
