#!/usr/bin/env python3
"""Isolated product map workspace and local asset regression inventory; retains every attempt."""
from pathlib import Path
import argparse,datetime as dt,hashlib,http.client,json,os,secrets,shutil,signal,socket,ssl,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(ROOT/'scripts/publicmaps'))
from pack import pack
sys.path.insert(0,str(ROOT/'scripts/mapassets'))
from build import build

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
PROJECTS=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--project',action='append',choices=PROJECTS);ap.add_argument('--base',choices=['/','/maps-service/'],default='/');ap.add_argument('--grep');ap.add_argument('--postal-url');ap.add_argument('--area-url');ap.add_argument('--saved-areas',action='store_true');ap.add_argument('--private-areas',action='store_true');ap.add_argument('--area-publication',action='store_true');ap.add_argument('--metadata',action='store_true');ap.add_argument('--workflows',action='store_true');ap.add_argument('--compatibility',action='store_true');ap.add_argument('--roads',action='store_true');ap.add_argument('--archive-report',type=Path);ap.add_argument('--unadmitted-extension',action='store_true');a=ap.parse_args()
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/('evidence/P10/road-selection-browser' if a.roads else 'evidence/P12/compatibility-browser' if a.compatibility else 'evidence/P12/workflow-browser' if a.workflows else 'evidence/P08/editor-browser-runs' if a.area_url else 'evidence/P07/explorer-runs' if a.postal_url else 'evidence/P06/map-runs')/stamp;run.mkdir(parents=True);runtime=ROOT/'.tools/mapexperience'/stamp;runtime.mkdir(parents=True)
    pkg=ROOT/'tests/e2e';go=str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go');children=[];created=False;name='maps-experience-'+secrets.token_hex(5);commands=[]
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p=2',GOMAXPROCS='2',PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(run),MAPS_PUBLIC_BASE=a.base)
    inputs=[Path(__file__),ROOT/'scripts/mapassets/build.py',ROOT/'scripts/publicmaps/pack.py',*list((ROOT/'internal/mapassets').glob('*.go')),*list((ROOT/'cmd/maps-assets').glob('*.go')),*list((ROOT/'apps/web/src/map-assets').glob('*.ts')),*[p for p in (pkg/'assets-app').iterdir() if p.is_file()],*list((pkg/'assets').glob('*.ts')),pkg/'assets.config.ts',pkg/'assets-vite.config.ts',pkg/'serve-assets.mjs',pkg/'playwright.config.ts',pkg/'package-lock.json',ROOT/'apps/web/package-lock.json',ROOT/'pipelines/basemap/schema.v1.json',*list((ROOT/'experiments/P02/cartographic/fonts').glob('*'))]
    inputs += [ROOT/'scripts/dev/maplibre-assets.mjs',*[ROOT/'apps/web/node_modules/maplibre-gl/dist'/n for n in ['maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs']]]
    inputs += [ROOT/'apps/web/vite.config.ts',ROOT/'apps/web/tsconfig.json',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'tests/e2e/mapexperience.config.ts',*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()],*list((ROOT/'tests/e2e/mapexperience').glob('*.ts')),*list((ROOT/'tests/map').glob('*.mjs')),ROOT/'tests/e2e/serve-workspace.mjs']
    if a.compatibility:inputs += [ROOT/'tests/e2e/compatibility.config.ts',ROOT/'tests/fixtures/savedroutes/native-directions.json',*list((ROOT/'tests/e2e/compatibility').glob('*.ts'))]
    if a.workflows:inputs += [ROOT/'tests/e2e/workflows.config.ts',ROOT/'tests/fixtures/workflows/replay.json',*list((ROOT/'tests/e2e/workflows').glob('*.ts'))]
    if a.roads:inputs += [ROOT/'tests/e2e/roads.config.ts',*list((ROOT/'tests/e2e/roads').glob('*.ts'))]
    if a.metadata:inputs += [ROOT/'tests/e2e/metadata.config.ts',*list((ROOT/'tests/e2e/metadata').glob('*.ts'))]
    if a.private_areas:inputs += [ROOT/'tests/e2e/privateareas.config.ts',*list((ROOT/'tests/e2e/privateareas').glob('*.ts')),ROOT/'tests/e2e/savedareas/fixtures.ts']
    if a.area_publication:inputs += [ROOT/'tests/e2e/areapublication.config.ts',*list((ROOT/'tests/e2e/areapublication').glob('*.ts')),ROOT/'tests/e2e/savedareas/fixtures.ts']
    if a.saved_areas:inputs += [ROOT/'tests/e2e/savedareas.config.ts',*list((ROOT/'tests/e2e/savedareas').glob('*.ts'))]
    if a.area_url:inputs += [ROOT/'tests/e2e/areas.config.ts',*list((ROOT/'tests/e2e/areas').glob('*.ts'))]
    if a.postal_url:inputs += [ROOT/'tests/e2e/postalexplorer.config.ts',*list((ROOT/'tests/e2e/postalexplorer').glob('*.ts'))]
    inputs += [ROOT/'go.mod',ROOT/'go.sum',ROOT/'cmd/maps-public/main.go',*list((ROOT/'internal/publicmaps').glob('*.go')),pkg/'package.json',ROOT/'apps/web/package.json',ROOT/'scripts/dev/owned_process.py']
    report=dict(status='running',started_at_utc=now(),errors=[],commands=commands,cases_passed=[],http=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},postal_fixture=bool(a.postal_url),selection=dict(projects=a.project or PROJECTS,base=a.base,grep=a.grep,kind='selective' if a.project or a.grep else 'fresh_current_inventory'),scope='Actual product workspace and native asset/public hosting regressions at root or subpath, separate-origin HTTPS fixture, tiny synthetic W01/W02 archive only. Local fixture TLS certificate exception is not production TLS acceptance. No identity/private-overlay/full-scenario/physical-device/source/India/production claim.',production_ready=False)
    if a.private_areas:report['scope']='Rendered Maps private area overlay on current Go authority/PostGIS and SessionController with fixed A/B fixture actors, native grants/revocation and pinned synthetic map bytes. Fixture actor selection is setup, not Java authentication. No actual Java integration, source/India/device/whole-unit or production acceptance.'
    def call(key,argv,timeout=90,required=True):
        at=now()
        with (run/(key+'.stdout')).open('w') as out,(run/(key+'.stderr')).open('w') as err:
            try:code=owned_run([str(x) for x in argv],cwd=ROOT,env=env,stdout=out,stderr=err,timeout=timeout).returncode
            except subprocess.TimeoutExpired:code=124
        commands.append(dict(name=key,argv=[str(x) for x in argv],exit_code=code,started_at_utc=at,finished_at_utc=now()))
        if code and required:raise RuntimeError(key+' failed; retained logs')
        return (run/(key+'.stdout')).read_text(),code
    def start(key,argv,extra=None):
        log=(run/(key+'.log')).open('w')
        try:p=subprocess.Popen([str(x) for x in argv],cwd=ROOT,env={**env,**(extra or {})},stdout=log,stderr=log,start_new_session=True)
        except BaseException:log.close();raise
        children.append((p,log));commands.append(dict(name=key,argv=[str(x) for x in argv],owned_pid=p.pid));return p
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
    inputs += project_inputs(ROOT,go,env,['./cmd/maps-assets','./cmd/maps-public','./cmd/maps-edge'],report)
    report['inputs_sha256'].update({str(p.relative_to(ROOT)):sha(p) for p in inputs})
    for p in inputs:
        snapshot=run/'sources'/(str(p.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(p.read_bytes())
    install_cancellation()
    try:
        for declared,installed in [(pkg/'package.json',pkg/'node_modules/@playwright/test/package.json'),(ROOT/'apps/web/package.json',ROOT/'apps/web/node_modules/maplibre-gl/package.json')]:
            package=json.loads(installed.read_text());wanted=json.loads(declared.read_text());expected=(wanted.get('dependencies',{})|wanted.get('devDependencies',{}))[package['name']]
            if package['version']!=expected:raise ValueError('installed dependency differs from exact pin '+package['name'])
            report.setdefault('package_versions',{})[package['name']]=package['version'];report['inputs_sha256'][str(installed.relative_to(ROOT))]=sha(installed)
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']);
        if not endpoint.strip().startswith('unix://'):raise ValueError('local Docker required')
        before,_=call('resources-before',['docker','ps','--all','--quiet','--no-trunc']);report['resources_before']=before.splitlines()
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/mapassets','./internal/publicmaps'])
        call('public-model',['node','--test',ROOT/'tests/map/model.test.mjs',ROOT/'tests/map/postal.test.mjs'])
        for binary in ['maps-assets','maps-public','maps-edge']:call('build-'+binary,[go,'build','-trimpath','-buildvcs=false','-o',runtime/binary,'./cmd/'+binary])
        fonts=ROOT/'experiments/P02/cartographic/fonts';bundle=runtime/'bundle';build(bundle);build(runtime/'repeat')
        if {p.relative_to(bundle):sha(p) for p in bundle.rglob('*') if p.is_file()}!={p.relative_to(runtime/'repeat'):sha(p) for p in (runtime/'repeat').rglob('*') if p.is_file()}:raise ValueError('nonreproducible asset bundle')
        report['cases_passed'].append('ReproducibleHashLockedLocalAssetBundle')
        reference=a.archive_report.resolve() if a.archive_report else ROOT/'evidence/P06/archive-runs/20261020T044240.680458Z/build-a/report.json'
        reference.relative_to(ROOT/'evidence/P06/archive-runs')
        source=json.loads(reference.read_text());archive=reference.parent/'archive/basemap.mbtiles'
        if source['status']!='passed' or sha(archive)!=source['archive']['sha256'] or any(sha(ROOT/n)!=h for n,h in source['inputs_sha256'].items()):raise ValueError('stale W01 archive')
        snapshot=runtime/'snapshot';revision,_=pack(archive,ROOT/'pipelines/basemap/schema.v1.json',snapshot)
        basemap_before={str(p.relative_to(snapshot)):{'sha256':sha(p),'mtime_ns':p.stat().st_mtime_ns,'bytes':p.stat().st_size} for p in snapshot.rglob('*') if p.is_file() and p.suffix in ['.mbtiles','.pmtiles']}
        if a.private_areas and not basemap_before:raise ValueError('Missing immutable basemap archive before overlay edits')
        if a.unadmitted_extension:
            marker=ROOT/'tests/fixtures/extensions/unvalidated-feed.json'
            shutil.copyfile(marker,snapshot/'unvalidated-feed.json')
            report['inputs_sha256'][str(marker.relative_to(ROOT))]=sha(marker)
            report['unadmitted_extension']=dict(path='unvalidated-feed.json',sha256=sha(marker),mounted_readonly=True,admitted=False)
            env['MAPS_UNADMITTED_EXTENSION']='owned-unvalidated'
        report['inputs_sha256'].update({str(reference.relative_to(ROOT)):sha(reference),str(archive.relative_to(ROOT)):sha(archive)})
        mp,pp,ap,httpsp,cp,ep=[port() for _ in range(6)]
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['platforms']['linux/arm64'];report['martin_image']=image
        created=True;call('start-martin',['docker','run','--detach','--name',name,'--label','mapsservice.experience.run='+stamp,'--pull','never','--platform','linux/arm64','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--cap-drop','ALL','--security-opt','no-new-privileges:true','--publish',f'127.0.0.1:{mp}:3000','--mount','type=bind,src='+str(snapshot)+',dst=/snapshot,readonly',image,'--workers','2','--cache-size','16','/snapshot/basemap.mbtiles'])
        ready(f'http://127.0.0.1:{mp}/catalog')
        mapsurl=f'https://localhost:{httpsp}/maps/';tilejson=mapsurl+'public/'+revision+'/basemap.json'
        config=dict(directory=str(snapshot),public_url=mapsurl,martin_url=f'http://127.0.0.1:{mp}',live_fixtures=False);(runtime/'public.json').write_text(json.dumps(config))
        public=start('public',[runtime/'maps-public'],dict(MAPS_PUBLIC_CONFIG=str(runtime/'public.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{pp}'));ready(f'http://127.0.0.1:{pp}/maps/public/{revision}/schema.json',public)
        c=dict(directory=str(bundle),public_url=mapsurl,tilejson=tilejson);(runtime/'assets.json').write_text(json.dumps(c))
        assetrev=hashlib.sha256((bundle/'manifest.json').read_bytes()+('\n'+tilejson+'\n'+mapsurl).encode()).hexdigest();release=mapsurl+'assets/'+assetrev+'/release.json'
        asset=start('assets',[runtime/'maps-assets'],dict(MAPS_ASSETS_CONFIG=str(runtime/'assets.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{ap}'));ready(f'http://127.0.0.1:{ap}/maps/assets/{assetrev}/release.json',asset)
        call('local-certificate',['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',runtime/'server.key','-out',runtime/'server.crt','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1'])
        env['VITE_PUBLIC_MAP_RELEASE']=release
        edge=start('edge',[runtime/'maps-edge'],dict(MAPS_LISTEN_ADDR=f'127.0.0.1:{ep}'));ready(f'http://127.0.0.1:{ep}/healthz',edge)
        call('client-typecheck',['npm','--prefix',ROOT/'apps/web','run','typecheck'])
        call('client-build',['node',ROOT/'apps/web/node_modules/vite/bin/vite.js','build',ROOT/'apps/web','--config',ROOT/'apps/web/vite.config.ts','--outDir',runtime/'web'])
        (run/'workspace-release.json').write_text(json.dumps(dict(release=release)))
        ingress=dict(workflowReplay=str(ROOT/'tests/fixtures/workflows/replay.json') if a.workflows else None,area=a.area_url,privateOverlays=a.private_areas,postal=a.postal_url,edge=f'http://127.0.0.1:{ep}',assets=f'http://127.0.0.1:{ap}',tiles=f'http://127.0.0.1:{pp}',mapsPort=httpsp,clientPort=cp,base=a.base);(runtime/'ingress.json').write_text(json.dumps(ingress))
        proxy=start('ingress',['node',pkg/'serve-workspace.mjs',runtime/'web',runtime/'ingress.json',runtime/'ready.json',runtime/'server.crt',runtime/'server.key']);ready(release,proxy)
        context=ssl.create_default_context(cafile=str(runtime/'server.crt'))
        def get(key,path,headers=None,method='GET',expected=200):
            conn=http.client.HTTPSConnection('localhost',httpsp,timeout=6,context=context);conn.request(method,path,headers=headers or {});r=conn.getresponse();b=r.read(4*1024*1024+1);h={k.lower():v for k,v in r.getheaders()};status=r.status;conn.close()
            (run/(key+'.bin')).write_bytes(b);report['http'].append(dict(name=key,path=path,method=method,status=status,headers=h,sha256=sha(run/(key+'.bin'))))
            if status!=expected:raise ValueError(key+' unexpected HTTP '+str(status))
            return b,h
        prefix='/maps/assets/'+assetrev+'/'
        raw,_=get('release',prefix+'release.json');index=json.loads(raw)
        for n,f in index['files'].items():
            key='asset-'+n.replace('/','-');body,h=get(key,prefix+n,{'Origin':f'https://localhost:{cp}'})
            if hashlib.sha256(body).hexdigest()!=f['sha256'] or h['content-type']!=f['content_type'] or h['access-control-allow-origin']!='*' or 'access-control-allow-credentials'in h or 'immutable'not in h['cache-control']:raise ValueError('asset identity/header '+n)
            get(key+'-304',prefix+n,{'If-None-Match':h['etag']},expected=304)
        for n in ['catalog','../schema.json','fonts/unknown.ttf','glyphs/768-1023.pbf','styles/streets.json?token=private']:
            get('denied-'+str(len(report['http'])),prefix+n,expected=404)
        get('write-denied',prefix+'release.json',method='POST',expected=405)
        get('preflight',prefix+'fonts/NotoSansKannada-Regular.ttf',{'Origin':f'https://localhost:{cp}','Access-Control-Request-Method':'GET'},method='OPTIONS',expected=204)
        get('credentials-denied',prefix+'release.json',{'Origin':'https://hostile.example','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'authorization'},method='OPTIONS',expected=403)
        for query in ['role=admin','highways=primary%27%3BDROP%20TABLE','state=unknown','pois=true']:
            get('public-filter-denied-'+str(len(report['http'])),'/maps/public/'+revision+'/tiles/14/11723/7596.mvt?'+query,expected=404)
        if a.unadmitted_extension:
            before_catalog=json.loads(__import__('urllib.request',fromlist=['urlopen']).urlopen(f'http://127.0.0.1:{mp}/catalog').read())
            get('unadmitted-capabilities',prefix+'capabilities.json')
            for extension in ['satellite','traffic','transit','unvalidated-feed.json']:
                get('unadmitted-'+extension.replace('.','-'),'/maps/public/'+revision+'/'+extension,expected=404)
            if sha(snapshot/'unvalidated-feed.json')!=report['unadmitted_extension']['sha256']:raise ValueError('unvalidated fixture changed')
            report['unadmitted_extension']['catalog_before']=before_catalog
        report['cases_passed'].append('EveryAssetHTTPSMIMEHashConditionalAndPublicCORS')
        # Validate exact served styles with the locked renderer specification, not a hand-rolled JSON check.
        for theme in ['streets','dark']:
            path=run/('asset-styles-'+theme+'.json.bin');call('validate-'+theme,['node',ROOT/'apps/web/node_modules/@maplibre/maplibre-gl-style-spec/dist/gl-style-validate.mjs',path])
            style=json.loads(path.read_text());known=json.loads((ROOT/'pipelines/basemap/schema.v1.json').read_text())['layers']
            if {l['source-layer'] for l in style['layers'] if 'source-layer'in l}!=set(known):raise ValueError('style/schema disagreement')
        report['cases_passed'].append('LockedStyleSchemaAndLocalDependencyAgreement')
        env.update(MAPS_ASSET_CLIENT=f'https://localhost:{cp}'+a.base,MAPS_ASSET_ORIGIN=f'https://localhost:{httpsp}')
        cli=pkg/'node_modules/@playwright/test/cli.js';argv=['node',cli,'test','--config',pkg/('privateareas.config.ts' if a.private_areas else 'areapublication.config.ts' if a.area_publication else 'roads.config.ts' if a.roads else 'compatibility.config.ts' if a.compatibility else 'workflows.config.ts' if a.workflows else 'metadata.config.ts' if a.metadata else 'savedareas.config.ts' if a.saved_areas else 'areas.config.ts' if a.area_url else 'postalexplorer.config.ts' if a.postal_url else 'mapexperience.config.ts')]
        for p in a.project or []:argv+=['--project',p]
        if a.grep:argv+=['--grep',a.grep]
        _,code=call('browser',argv,timeout=890,required=False);result=json.loads((run/'playwright.json').read_text());report['stats']=result['stats']
        if code or result['stats'].get('unexpected') or result['stats'].get('skipped'):raise ValueError('browser inventory failed')
        if not a.grep and result['stats'].get('expected')!=(2 if a.private_areas else 1 if a.area_publication else 10 if a.roads else 11 if a.compatibility else 7 if a.workflows else 9 if a.metadata else 12 if a.saved_areas else 10 if a.area_url else 8 if a.postal_url else 12)*len(a.project or PROJECTS):raise ValueError('browser inventory incomplete')
        if a.roads:report['scope']='Rendered explicit road selection on actual routing-owned PostGIS store with the retained tiny native curved catalogue, fixed in-process principal and pinned public map assets. No live native computation per browser request, product identity, source/India/device/full-original/production acceptance.'
        if a.compatibility:report['scope']='Rendered client compatibility using actual isolated Go/PostGIS area/saved stores, native public asset serving and explicitly retained public search/postal/directions transport replay. Graphics/geolocation faults are platform injections. Five pinned desktop/emulated-mobile projects; no physical device, authenticated product, fresh native public routing, source/India/language expansion or production acceptance.'
        if a.unadmitted_extension:
            after_catalog=json.loads(__import__('urllib.request',fromlist=['urlopen']).urlopen(f'http://127.0.0.1:{mp}/catalog').read())
            if after_catalog!=before_catalog or sha(snapshot/'unvalidated-feed.json')!=report['unadmitted_extension']['sha256']:raise ValueError('extension auto-published or changed')
            report['unadmitted_extension']['catalog_after']=after_catalog
            report['unadmitted_extension']['active_release_before_after_sha256']=hashlib.sha256(raw).hexdigest()
            get('unadmitted-release-after',prefix+'release.json')
            if (run/'unadmitted-release-after.bin').read_bytes()!=(run/'release.bin').read_bytes():raise ValueError('active asset release changed')
            report['cases_passed'].append('UnadmittedMountedFileCannotPublishExtensionAndCoreEditorRemainsUsable')
        if a.private_areas:
            basemap_after={str(p.relative_to(snapshot)):{'sha256':sha(p),'mtime_ns':p.stat().st_mtime_ns,'bytes':p.stat().st_size} for p in snapshot.rglob('*') if p.is_file() and p.suffix in ['.mbtiles','.pmtiles']}
            if basemap_after!=basemap_before:raise ValueError('Private edit rebuilt or changed public basemap')
            report['private_overlay_basemap_preservation']={'before':basemap_before,'after':basemap_after,'unchanged':True}
        report['browser_revisions']=json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text());report['cases_passed'].append('RenderedPublicWorkspaceControlsFiltersInspectionLocationAndRecovery')
        report.update(asset_revision=assetrev,tile_revision=revision,release_url=release,bundle_manifest_sha256=sha(bundle/'manifest.json'),bundle_files_sha256={str(p.relative_to(bundle)):sha(p) for p in bundle.rglob('*') if p.is_file()},build_sha256={str(p.relative_to(ROOT)):sha(p) for p in [runtime/'maps-assets',runtime/'maps-public',*[p for p in (runtime/'web').rglob('*') if p.is_file()]]})
        shutil.copytree(bundle,run/'bundle');shutil.copyfile(runtime/'server.crt',run/'fixture-certificate.crt')
    except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
    finally:
        for child,log in reversed(children):
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
            log.close()
        if created:
            owner,code=call('owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.experience.run"}}',name],required=False)
            call('martin-logs',['docker','logs','--tail','80',name],required=False)
            if not code and owner.strip()==stamp:call('cleanup-owned',['docker','rm','--force','--volumes',name],required=False)
            else:report['errors'].append('cleanup owner mismatch')
            after,_=call('resources-after',['docker','ps','--all','--quiet','--no-trunc'],required=False)
            if not set(report.get('resources_before',[])).issubset(after.splitlines()):report['errors'].append('unrelated resources missing')
        if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):report['errors'].append('inputs changed during run')
        report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=now(),artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),stats=report.get('stats'),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())
