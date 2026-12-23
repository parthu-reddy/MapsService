#!/usr/bin/env python3
"""Independent second-origin public MapLibre client inventory; retains every attempt."""
from pathlib import Path
import argparse,datetime as dt,hashlib,http.client,json,os,secrets,shutil,signal,socket,ssl,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(ROOT/'scripts/publicmaps'))
from pack import pack
sys.path.insert(0,str(ROOT/'scripts/basemap'))
from archive_run import resolve
sys.path.insert(0,str(ROOT/'scripts/mapassets'))
from build import build

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
PROJECTS=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--project',action='append',choices=PROJECTS);ap.add_argument('--base',choices=['/','/maps-service/'],default='/');ap.add_argument('--grep');ap.add_argument('--private-overlay-url');ap.add_argument('--archive-report',type=Path);a=ap.parse_args()
    if a.private_overlay_url:
        import urllib.parse
        u=urllib.parse.urlsplit(a.private_overlay_url)
        if u.scheme!='http' or u.hostname!='127.0.0.1' or not u.port or u.path or u.query or u.fragment or u.username or u.password:raise ValueError('owned_private_fixture_origin_required')
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P06/independent-runs'/stamp;run.mkdir(parents=True);runtime=ROOT/'.tools/independentmaps'/stamp;runtime.mkdir(parents=True)
    pkg=ROOT/'tests/e2e';go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');children=[];owned_containers=[];name='maps-independent-'+secrets.token_hex(5);commands=[]
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p=2',PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(run),MAPS_PUBLIC_BASE=a.base)
    inputs=[Path(__file__),ROOT/'scripts/mapassets/build.py',ROOT/'scripts/publicmaps/pack.py',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/technology/P02-candidates.json',ROOT/'pipelines/basemap/schema.v1.json',pkg/'playwright.config.ts',pkg/'independent.config.ts',pkg/'recording.ts',pkg/'independent-vite.config.ts',pkg/'serve-independent.mjs',pkg/'package.json',pkg/'package-lock.json',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json']
    inputs += [*[p for p in (ROOT/'examples/public-map-client').rglob('*') if p.is_file()],*list((pkg/'independent').glob('*.ts')),*list((ROOT/'experiments/P02/cartographic/fonts').glob('*'))]
    inputs += [*[p for folder in ['internal/mapassets','internal/publicmaps','cmd/maps-assets','cmd/maps-public'] for p in (ROOT/folder).glob('*.go')],*[ROOT/'apps/web/node_modules/maplibre-gl/dist'/n for n in ['maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs']]]
    inputs += [ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/basemap/seams.py',ROOT/'scripts/testing/browser_inventory.py',ROOT/'scripts/basemap/archive_run.py',ROOT/'config/contracts/workloads.v1.json']
    report=dict(status='running',started_at_utc=now(),errors=[],commands=commands,cases_passed=[],http=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},selection=dict(projects=a.project or PROJECTS,base=a.base,grep=a.grep,kind='selective' if a.project or a.grep else 'fresh_current_inventory'),scope='Independent MapLibre consumer with no app imports/API, public root/subpath and separate-origin HTTPS, standard and 128-boundary synthetic archives. Local fixture TLS certificate exception is not production TLS acceptance. No identity/private-overlay/full-scenario/physical-device/source/India/production claim.',production_ready=False)
    if a.private_overlay_url:report['scope']='Independent MapLibre viewport with optional actual fixed-principal native GeoJSON fixture, two actors, adopted emulated profiles and scoped renderer/GPU-process memory. No Java authentication, physical hardware, rated capacity, actual-source or production claim.'
    def call(key,argv,timeout=90,required=True):
        at=now();started=time.monotonic();row=dict(name=key,argv=[str(x) for x in argv],run_id=stamp,operation='independent_fixture',stage=key,started_at_utc=at,exit_code=None);commands.append(row)
        with (run/(key+'.stdout')).open('w') as out,(run/(key+'.stderr')).open('w') as err:
            try:code=owned_run([str(x) for x in argv],cwd=ROOT,env=env,stdout=out,stderr=err,timeout=timeout).returncode
            except subprocess.TimeoutExpired:code=124;row['error_kind']='deadline'
            except BaseException:
                row.update(error_kind='interrupted',finished_at_utc=now(),elapsed_seconds=round(time.monotonic()-started,3));raise
        row.update(exit_code=code,finished_at_utc=now(),elapsed_seconds=round(time.monotonic()-started,3))
        if code and required:raise RuntimeError(key+' failed; retained logs')
        return (run/(key+'.stdout')).read_text(),code
    def start(key,argv,extra=None):
        log=(run/(key+'.log')).open('w');p=subprocess.Popen([str(x) for x in argv],cwd=ROOT,env={**env,**(extra or {})},stdout=log,stderr=log,start_new_session=True);children.append((p,log));commands.append(dict(name=key,argv=[str(x) for x in argv],owned_pid=p.pid));return p
    def ready(url,child=None):
        import urllib.request
        for _ in range(80):
            try:
                with urllib.request.urlopen(url,timeout=1,context=ssl._create_unverified_context()) as response:
                    if response.status==200:return
            except OSError:pass
            if child is not None and child.poll() is not None:raise RuntimeError('owned process exited during readiness')
            time.sleep(.15)
        raise RuntimeError('bounded readiness failed '+url)
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./cmd/maps-assets','./cmd/maps-public'],report)
    report['inputs_sha256'].update({str(p.relative_to(ROOT)):sha(p) for p in inputs})
    for p in inputs:
        snapshot=run/'sources'/(str(p.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(p.read_bytes())
    install_cancellation()
    try:
        import re
        imports=re.findall(r"(?:from\s+|import\s*)['\"]([^'\"]+)",(ROOT/'examples/public-map-client/main.ts').read_text())
        if set(imports)!={'maplibre-gl','maplibre-gl/dist/maplibre-gl.css','./style.css'}:raise ValueError('independent client import boundary changed')
        report['independent_imports']=imports
        for declared,installed in [(pkg/'package.json',pkg/'node_modules/@playwright/test/package.json'),(ROOT/'apps/web/package.json',ROOT/'apps/web/node_modules/maplibre-gl/package.json')]:
            package=json.loads(installed.read_text());wanted=json.loads(declared.read_text());expected=(wanted.get('dependencies',{})|wanted.get('devDependencies',{}))[package['name']]
            if package['version']!=expected:raise ValueError('installed dependency differs from exact pin '+package['name'])
            report.setdefault('package_versions',{})[package['name']]=package['version'];report['inputs_sha256'][str(installed.relative_to(ROOT))]=sha(installed)
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']);
        if not endpoint.strip().startswith('unix://'):raise ValueError('local Docker required')
        before,_=call('resources-before',['docker','ps','--all','--quiet','--no-trunc']);report['resources_before']=before.splitlines()
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/mapassets','./internal/publicmaps'])
        for binary in ['maps-assets','maps-public']:call('build-'+binary,[go,'build','-trimpath','-buildvcs=false','-o',runtime/binary,'./cmd/'+binary])
        fonts=ROOT/'experiments/P02/cartographic/fonts';bundle=runtime/'bundle';build(bundle);build(runtime/'repeat')
        if {p.relative_to(bundle):sha(p) for p in bundle.rglob('*') if p.is_file()}!={p.relative_to(runtime/'repeat'):sha(p) for p in (runtime/'repeat').rglob('*') if p.is_file()}:raise ValueError('nonreproducible asset bundle')
        report['cases_passed'].append('ReproducibleHashLockedLocalAssetBundle')
        reference=resolve(a.archive_report);source=json.loads(reference.read_text());archive=reference.parent/'archive/basemap.mbtiles'
        if source['status']!='passed' or sha(archive)!=source['archive']['sha256'] or any(sha(ROOT/n)!=h for n,h in source['inputs_sha256'].items()):raise ValueError('stale W01 archive')
        sys.path.insert(0,str(ROOT/'scripts/basemap'))
        from seams import verify as verify_seams
        semantic=reference.parent/'semantic-tiles.json'
        if sha(semantic)!=source['artifacts_sha256']['semantic-tiles.json']:raise ValueError('decoded archive bytes changed')
        seam_oracle=verify_seams(json.loads(semantic.read_text()))
        (run/'decoded-seams.json').write_text(json.dumps(seam_oracle,indent=2)+'\n')
        report['inputs_sha256'][str(semantic.relative_to(ROOT))]=sha(semantic)
        snapshot=runtime/'snapshot';revision,_=pack(archive,ROOT/'pipelines/basemap/schema.v1.json',snapshot)
        report['inputs_sha256'].update({str(reference.relative_to(ROOT)):sha(reference),str(archive.relative_to(ROOT)):sha(archive)})
        mp,pp,ap,httpsp,cp,ep=[port() for _ in range(6)]
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['platforms']['linux/arm64'];report['martin_image']=image
        owned_containers.append(name);call('start-martin',['docker','run','--detach','--name',name,'--label','mapsservice.independent.run='+stamp,'--pull','never','--platform','linux/arm64','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--cap-drop','ALL','--security-opt','no-new-privileges:true','--publish',f'127.0.0.1:{mp}:3000','--mount','type=bind,src='+str(snapshot)+',dst=/snapshot,readonly',image,'--workers','2','--cache-size','16','/snapshot/basemap.mbtiles'])
        ready(f'http://127.0.0.1:{mp}/catalog')
        mapsurl=f'https://127.0.0.1:{httpsp}/maps/';tilejson=mapsurl+'public/'+revision+'/basemap.json'
        config=dict(directory=str(snapshot),public_url=mapsurl,martin_url=f'http://127.0.0.1:{mp}',live_fixtures=False);(runtime/'public.json').write_text(json.dumps(config))
        public=start('public',[runtime/'maps-public'],dict(MAPS_PUBLIC_CONFIG=str(runtime/'public.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{pp}'));ready(f'http://127.0.0.1:{pp}/maps/public/{revision}/schema.json',public)
        c=dict(directory=str(bundle),public_url=mapsurl,tilejson=tilejson);(runtime/'assets.json').write_text(json.dumps(c))
        assetrev=hashlib.sha256((bundle/'manifest.json').read_bytes()+('\n'+tilejson+'\n'+mapsurl).encode()).hexdigest();release=mapsurl+'assets/'+assetrev+'/release.json'
        asset=start('assets',[runtime/'maps-assets'],dict(MAPS_ASSETS_CONFIG=str(runtime/'assets.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{ap}'));ready(f'http://127.0.0.1:{ap}/maps/assets/{assetrev}/release.json',asset)
        call('local-certificate',['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',runtime/'server.key','-out',runtime/'server.crt','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1'])
        # A second bounded native archive/server shares only the public ingress.
        dense_reference=reference.parent.parent/'dense-128/report.json';dense_report=json.loads(dense_reference.read_text());dense_archive=dense_reference.parent/'archive/basemap.mbtiles'
        if dense_report['status']!='passed' or sha(dense_archive)!=dense_report['archive']['sha256']:raise ValueError('dense archive identity')
        for n,h in dense_report['inputs_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('stale dense archive '+n)
        report['inputs_sha256'].update({str(dense_reference.relative_to(ROOT)):sha(dense_reference),str(dense_archive.relative_to(ROOT)):sha(dense_archive)})
        # The density archive declares only populated layers. Complete its
        # display schema with six explicitly empty layers, preserving its valid
        # extent and every tile byte. Retain the original and both hashes.
        import sqlite3
        display_archive=runtime/'dense-display.mbtiles';shutil.copyfile(dense_archive,display_archive)
        with sqlite3.connect(display_archive) as db:
            old_extent=db.execute("SELECT value FROM metadata WHERE name='bounds'").fetchone()[0]
            before_tiles=list(db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles ORDER BY 1,2,3'))
            metadata=json.loads(db.execute("SELECT value FROM metadata WHERE name='json'").fetchone()[0])
            with sqlite3.connect('file:'+str(archive)+'?mode=ro',uri=True) as reference_db:
                declared=json.loads(reference_db.execute("SELECT value FROM metadata WHERE name='json'").fetchone()[0])['vector_layers']
            existing={layer['id'] for layer in metadata['vector_layers']}
            metadata['vector_layers'] += [layer for layer in declared if layer['id'] not in existing]
            db.execute("UPDATE metadata SET value=? WHERE name='json'",(json.dumps(metadata),))
            if before_tiles!=list(db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles ORDER BY 1,2,3')):raise ValueError('display metadata changed tile bytes')
        report['dense_display_derivative']=dict(source_sha256=sha(dense_archive),display_sha256=sha(display_archive),old_extent=old_extent,new_extent=old_extent,declared_empty_layers=sorted(set(layer['id'] for layer in declared)-existing),tile_bytes_preserved=True)
        dense_snapshot=runtime/'dense-snapshot';dense_revision,_=pack(display_archive,ROOT/'pipelines/basemap/schema.v1.json',dense_snapshot)
        dm,dp=port(),port();dense_name=name+'-dense';owned_containers.append(dense_name)
        call('start-dense-martin',['docker','run','--detach','--name',dense_name,'--label','mapsservice.independent.run='+stamp,'--pull','never','--platform','linux/arm64','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--cap-drop','ALL','--security-opt','no-new-privileges:true','--publish',f'127.0.0.1:{dm}:3000','--mount','type=bind,src='+str(dense_snapshot)+',dst=/snapshot,readonly',image,'--workers','2','--cache-size','16','/snapshot/basemap.mbtiles'])
        ready(f'http://127.0.0.1:{dm}/catalog')
        (runtime/'dense-public.json').write_text(json.dumps(dict(directory=str(dense_snapshot),public_url=mapsurl,martin_url=f'http://127.0.0.1:{dm}',live_fixtures=False)))
        dense_public=start('dense-public',[runtime/'maps-public'],dict(MAPS_PUBLIC_CONFIG=str(runtime/'dense-public.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{dp}'));ready(f'http://127.0.0.1:{dp}/maps/public/{dense_revision}/schema.json',dense_public)
        call('client-typecheck',['node',ROOT/'apps/web/node_modules/typescript/bin/tsc','--project',ROOT/'examples/public-map-client/tsconfig.json'])
        call('client-build',['node',ROOT/'apps/web/node_modules/vite/bin/vite.js','build','--config',pkg/'independent-vite.config.ts','--outDir',runtime/'web'])
        client_config=dict(styles={t:mapsurl+'assets/'+assetrev+'/styles/'+t+'.json' for t in ['streets','dark']},tilejson=tilejson,dense_tilejson=mapsurl+'public/'+dense_revision+'/basemap.json')
        if a.private_overlay_url:client_config['private_overlay_url']='/api/v1/areas/overlay/0/0/0'
        (runtime/'web/config.json').write_text(json.dumps(client_config));(run/'client-config.json').write_text(json.dumps(client_config))
        ingress=dict(assets=f'http://127.0.0.1:{ap}',tiles=f'http://127.0.0.1:{pp}',dense=f'http://127.0.0.1:{dp}',denseRevision=dense_revision,auditFile=str(run/'ingress-observations.jsonl'),mapsPort=httpsp,clientPort=cp,base=a.base,privateOverlayOrigin=a.private_overlay_url);(runtime/'ingress.json').write_text(json.dumps(ingress))
        proxy=start('ingress',['node',pkg/'serve-independent.mjs',runtime/'web',runtime/'ingress.json',runtime/'ready.json',runtime/'server.crt',runtime/'server.key']);ready(release,proxy)
        context=ssl.create_default_context(cafile=str(runtime/'server.crt'))
        def get(key,path,headers=None,method='GET',expected=200):
            conn=http.client.HTTPSConnection('localhost',httpsp,timeout=6,context=context);conn.request(method,path,headers=headers or {});r=conn.getresponse();b=r.read(4*1024*1024+1);h={k.lower():v for k,v in r.getheaders()};status=r.status;conn.close()
            (run/(key+'.bin')).write_bytes(b);report['http'].append(dict(name=key,path=path,method=method,status=status,headers=h,sha256=sha(run/(key+'.bin'))))
            if status!=expected:raise ValueError(key+' unexpected HTTP '+str(status))
            return b,h
        prefix='/maps/assets/'+assetrev+'/'
        raw,_=get('release',prefix+'release.json');index=json.loads(raw)
        for n,f in index['files'].items():
            key='asset-'+n.replace('/','-');body,h=get(key,prefix+n,{'Origin':f'https://127.0.0.1:{cp}'})
            if hashlib.sha256(body).hexdigest()!=f['sha256'] or h['content-type']!=f['content_type'] or h['access-control-allow-origin']!='*' or 'access-control-allow-credentials'in h or 'immutable'not in h['cache-control']:raise ValueError('asset identity/header '+n)
            get(key+'-304',prefix+n,{'If-None-Match':h['etag']},expected=304)
        for n in ['catalog','../schema.json','fonts/unknown.ttf','glyphs/9984-10239.pbf','styles/streets.json?token=private']:
            get('denied-'+str(len(report['http'])),prefix+n,expected=404)
        get('write-denied',prefix+'release.json',method='POST',expected=405)
        get('preflight',prefix+'fonts/NotoSansKannada-Regular.ttf',{'Origin':f'https://127.0.0.1:{cp}','Access-Control-Request-Method':'GET'},method='OPTIONS',expected=204)
        get('credentials-denied',prefix+'release.json',{'Origin':'https://hostile.example','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'authorization'},method='OPTIONS',expected=403)
        for query in ['role=admin','highways=primary%27%3BDROP%20TABLE','state=unknown','pois=true']:
            get('public-filter-denied-'+str(len(report['http'])),'/maps/public/'+revision+'/tiles/14/11723/7596.mvt?'+query,expected=404)
        # An address the manifest does not list is an empty tile the other origin can read, not a network failure.
        body,headers=get('absent-tile','/maps/public/'+revision+'/tiles/14/0/0.mvt',{'Origin':f'https://127.0.0.1:{cp}'},expected=204)
        if body or headers.get('access-control-allow-origin')!='*':raise ValueError('absent tile must be an empty public tile')
        encoded=reference.parent/'tiles.json'
        if sha(encoded)!=source['artifacts_sha256']['tiles.json']:raise ValueError('encoded archive bytes changed')
        import base64
        encoded_tiles=json.loads(encoded.read_text());wire=[]
        for x,y in [(11723,7595),(11723,7596),(11724,7595),(11724,7596)]:
            body,headers=get(f'seam-{x}-{y}',f'/maps/public/{revision}/tiles/14/{x}/{y}.mvt',{'Accept-Encoding':'identity'})
            expected=next(t for t in encoded_tiles if (t['z'],t['x'],t['y'])==(14,x,y))
            if body!=base64.b64decode(expected['base64']):raise ValueError('wire seam bytes differ from decoded archive')
            wire.append(dict(x=x,y=y,sha256=hashlib.sha256(body).hexdigest(),bytes=len(body)))
        (run/'seam-wire.json').write_text(json.dumps(wire,indent=2)+'\n');report['inputs_sha256'][str(encoded.relative_to(ROOT))]=sha(encoded)
        report['cases_passed'].append('EveryAssetHTTPSMIMEHashConditionalAndPublicCORS')
        # Validate exact served styles with the locked renderer specification, not a hand-rolled JSON check.
        for theme in ['streets','dark']:
            path=run/('asset-styles-'+theme+'.json.bin');call('validate-'+theme,['node',ROOT/'apps/web/node_modules/@maplibre/maplibre-gl-style-spec/dist/gl-style-validate.mjs',path])
            style=json.loads(path.read_text());known=json.loads((ROOT/'pipelines/basemap/schema.v1.json').read_text())['layers']
            if {l['source-layer'] for l in style['layers'] if 'source-layer'in l}!=set(known):raise ValueError('style/schema disagreement')
        report['cases_passed'].append('LockedStyleSchemaAndLocalDependencyAgreement')
        env.update(MAPS_ASSET_CLIENT=f'https://127.0.0.1:{cp}'+a.base,MAPS_ASSET_ORIGIN=f'https://127.0.0.1:{httpsp}',MAPS_VIEWPORT_ACTORS='owned' if a.private_overlay_url else '')
        cli=pkg/'node_modules/@playwright/test/cli.js';argv=['node',cli,'test','--config',pkg/'independent.config.ts']
        for p in a.project or []:argv+=['--project',p]
        if a.grep:argv+=['--grep',a.grep]
        listed,_=call('browser-inventory',argv+['--list','--reporter=json'],timeout=30)
        sys.path.insert(0,str(ROOT/'scripts/testing'))
        from browser_inventory import verify
        _,code=call('browser',argv,timeout=890,required=False);result=json.loads((run/'playwright.json').read_text());report['stats']=result['stats']
        if code or result['stats'].get('unexpected') or result['stats'].get('skipped'):raise ValueError('browser inventory failed')
        # Every planned cell ran and passed, however many tests the spec holds.
        report['passed_cells']=verify(json.loads(listed),result)
        observed=[json.loads(line) for line in (run/'ingress-observations.jsonl').read_text().splitlines()]
        public_observed=[r for r in observed if r['surface']=='public']
        if any(r['cookie'] or r['authorization'] for r in public_observed):raise ValueError('public request sent credentials')
        if not any(r['surface']=='client' and 'public_client_canary=owned_fixture' in (r['cookie'] or '') for r in observed):raise ValueError('normal-navigation cookie canary not exercised')
        report['credential_observations']=dict(public_requests=len(public_observed),public_credential_requests=0,client_cookie_canary_observed=True,oracle='Raw owned HTTPS ingress request headers, independent of browser header visibility')
        report['browser_revisions']=json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text());report['cases_passed'].append(('IndependentTwoActorViewportBudget' if a.private_overlay_url else 'IndependentPublicChainControlsEmptyDenseViewportAndGraphicsRecovery'))
        report.update(asset_revision=assetrev,tile_revision=revision,dense_tile_revision=dense_revision,release_url=release,bundle_manifest_sha256=sha(bundle/'manifest.json'),bundle_files_sha256={str(p.relative_to(bundle)):sha(p) for p in bundle.rglob('*') if p.is_file()},build_sha256={str(p.relative_to(ROOT)):sha(p) for p in [runtime/'maps-assets',runtime/'maps-public',*[p for p in (runtime/'web').rglob('*') if p.is_file()]]})
        shutil.copytree(bundle,run/'bundle');shutil.copyfile(runtime/'server.crt',run/'fixture-certificate.crt')
    except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
    finally:
        for child,log in reversed(children):
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
            log.close()
        for owned_name in reversed(owned_containers):
            owner,code=call('owner-'+owned_name,['docker','inspect','--format','{{index .Config.Labels "mapsservice.independent.run"}}',owned_name],required=False)
            call('martin-logs-'+owned_name,['docker','logs','--tail','80',owned_name],required=False)
            if not code and owner.strip()==stamp:call('cleanup-owned-'+owned_name,['docker','rm','--force','--volumes',owned_name],required=False)
            else:report['errors'].append('cleanup owner mismatch')
            after,_=call('resources-after-'+owned_name,['docker','ps','--all','--quiet','--no-trunc'],required=False)
            if not set(report.get('resources_before',[])).issubset(after.splitlines()):report['errors'].append('unrelated resources missing')
        if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):report['errors'].append('inputs changed during run')
        report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=now(),artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),stats=report.get('stats'),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())
