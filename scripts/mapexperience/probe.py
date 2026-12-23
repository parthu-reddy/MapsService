#!/usr/bin/env python3
"""Isolated product map workspace and local asset regression inventory; retains every attempt."""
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--terrain-raster',type=Path,help='existing converted raster for explicitly approved bounded local source');ap.add_argument('--terrain-reference',type=Path);ap.add_argument('--terrain',action='store_true',help='owned synthetic terrain HTTP source and actual workspace rendering, no actual-source activation');ap.add_argument('--project',action='append',choices=[*PROJECTS,'safari','chrome']);ap.add_argument('--base',choices=['/','/maps-service/'],default='/');ap.add_argument('--grep');ap.add_argument('--postal-url');ap.add_argument('--area-url');ap.add_argument('--saved-areas',action='store_true');ap.add_argument('--private-areas',action='store_true');ap.add_argument('--area-publication',action='store_true');ap.add_argument('--metadata',action='store_true');ap.add_argument('--workflows',action='store_true');ap.add_argument('--compatibility',action='store_true');ap.add_argument('--voiceover',action='store_true',help='only from scripts/compatibility/voiceover.py: plain HTTP for the real Safari and Chrome');ap.add_argument('--roads',action='store_true');ap.add_argument('--archive-report',type=Path);ap.add_argument('--unadmitted-extension',action='store_true');ap.add_argument('--inspector',action='store_true',help='compose native public map with pinned source-detail fixture');a=ap.parse_args()
    if a.inspector and any([a.private_areas,a.saved_areas,a.area_url,a.postal_url,a.workflows,a.compatibility,a.metadata,a.roads,a.area_publication]):ap.error('--inspector is a distinct public inspection selection')
    if a.terrain_raster and (not a.terrain or not a.terrain_reference):ap.error('actual terrain requires terrain mode and independent original-TIFF reference')
    if a.terrain and any([a.inspector,a.private_areas,a.saved_areas,a.area_url,a.postal_url,a.workflows,a.compatibility,a.metadata,a.roads,a.area_publication,a.unadmitted_extension]):ap.error('--terrain is a distinct elevation selection')
    if a.voiceover and not (a.workflows and a.compatibility):ap.error('--voiceover runs on the compatibility fixture')
    scheme='http' if a.voiceover else 'https'
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/('evidence/P10/road-selection-browser' if a.roads else 'evidence/P12/compatibility-browser' if a.compatibility else 'evidence/P12/workflow-browser' if a.workflows else 'evidence/P08/editor-browser-runs' if a.area_url else 'evidence/P07/explorer-runs' if a.postal_url else 'evidence/P06/map-runs')/stamp;run.mkdir(parents=True);runtime=ROOT/'.tools/mapexperience'/stamp;runtime.mkdir(parents=True)
    pkg=ROOT/'tests/e2e';go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');children=[];created=False;name='maps-experience-'+secrets.token_hex(5);commands=[]
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p=2',GOMAXPROCS='2',PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(run),MAPS_PUBLIC_BASE=a.base)
    inputs=[Path(__file__),ROOT/'scripts/mapassets/build.py',ROOT/'scripts/publicmaps/pack.py',*list((ROOT/'internal/mapassets').glob('*.go')),*list((ROOT/'cmd/maps-assets').glob('*.go')),*list((ROOT/'apps/web/src/map-assets').glob('*.ts')),*[p for p in (pkg/'assets-app').iterdir() if p.is_file()],*list((pkg/'assets').glob('*.ts')),pkg/'assets.config.ts',pkg/'assets-vite.config.ts',pkg/'serve-assets.mjs',pkg/'playwright.config.ts',pkg/'package-lock.json',ROOT/'apps/web/package-lock.json',ROOT/'pipelines/basemap/schema.v1.json',*list((ROOT/'experiments/P02/cartographic/fonts').glob('*'))]
    inputs += [ROOT/'scripts/dev/maplibre-assets.mjs',*[ROOT/'apps/web/node_modules/maplibre-gl/dist'/n for n in ['maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs']]]
    inputs += [ROOT/'apps/web/vite.config.ts',ROOT/'apps/web/tsconfig.json',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'tests/e2e/mapexperience.config.ts',*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()],*list((ROOT/'tests/e2e/mapexperience').glob('*.ts')),*list((ROOT/'tests/map').glob('*.mjs')),ROOT/'tests/e2e/serve-workspace.mjs',ROOT/'tests/e2e/release-fixture.mjs']
    if a.terrain_raster:
        a.terrain_raster=a.terrain_raster.resolve();a.terrain_reference=a.terrain_reference.resolve();a.terrain_raster.relative_to(ROOT/'evidence');a.terrain_reference.relative_to(ROOT/'evidence')
        decision=ROOT/'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources/dem-source-use-decision-2026-11-02.json'
        inputs += [a.terrain_raster/'manifest.json',a.terrain_raster/'raster.f32',a.terrain_reference,decision,ROOT/'scripts/terrain/reference_raster.py']
    if a.terrain:inputs += [ROOT/'tests/e2e/terrain.config.ts',*list((ROOT/'tests/e2e/terrain').glob('*.ts')),*list((ROOT/'internal/terrain').glob('*.go'))]
    if a.compatibility or a.workflows:inputs += [ROOT/'tests/e2e/recording.ts']
    if a.voiceover:inputs += [pkg/'voiceover.config.ts',*[p for p in (pkg/'voiceover').iterdir() if p.is_file()]]
    if a.compatibility:inputs += [ROOT/'tests/e2e/compatibility.config.ts',ROOT/'tests/fixtures/savedroutes/native-directions.json',*list((ROOT/'tests/e2e/compatibility').glob('*.ts'))]
    if a.workflows:inputs += [ROOT/'tests/e2e/workflows.config.ts',ROOT/'tests/fixtures/workflows/replay.json',*list((ROOT/'tests/e2e/workflows').glob('*.ts'))]
    if a.roads:inputs += [ROOT/'tests/e2e/roads.config.ts',*list((ROOT/'tests/e2e/roads').glob('*.ts'))]
    if a.metadata:inputs += [ROOT/'tests/e2e/metadata.config.ts',*list((ROOT/'tests/e2e/metadata').glob('*.ts'))]
    if a.private_areas:inputs += [ROOT/'tests/e2e/privateareas.config.ts',*list((ROOT/'tests/e2e/privateareas').glob('*.ts')),ROOT/'tests/e2e/savedareas/fixtures.ts']
    if a.area_publication:inputs += [ROOT/'tests/e2e/areapublication.config.ts',*list((ROOT/'tests/e2e/areapublication').glob('*.ts')),ROOT/'tests/e2e/savedareas/fixtures.ts']
    if a.saved_areas:inputs += [ROOT/'tests/e2e/savedareas.config.ts',*list((ROOT/'tests/e2e/savedareas').glob('*.ts'))]
    if a.area_url:inputs += [ROOT/'tests/e2e/areas.config.ts',*list((ROOT/'tests/e2e/areas').glob('*.ts'))]
    if a.postal_url:inputs += [ROOT/'tests/e2e/postalexplorer.config.ts',*list((ROOT/'tests/e2e/postalexplorer').glob('*.ts'))]
    inputs += [ROOT/'scripts/testing/browser_inventory.py',ROOT/'scripts/basemap/archive_run.py']
    inputs += [ROOT/'go.mod',ROOT/'go.sum',ROOT/'cmd/maps-public/main.go',*list((ROOT/'internal/publicmaps').glob('*.go')),pkg/'package.json',ROOT/'apps/web/package.json',ROOT/'scripts/dev/owned_process.py']
    report=dict(status='running',started_at_utc=now(),errors=[],commands=commands,cases_passed=[],http=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},postal_fixture=bool(a.postal_url),selection=dict(resource_observer=env.get('VITE_MAPS_RESOURCE_OBSERVER','disabled'),projects=a.project or PROJECTS,base=a.base,grep=a.grep,kind='selective' if a.project or a.grep else 'fresh_current_inventory'),scope='Actual product workspace and native asset/public hosting regressions at root or subpath, separate-origin HTTPS fixture, tiny synthetic W01/W02 archive only. Local fixture TLS certificate exception is not production TLS acceptance. No identity/private-overlay/full-scenario/physical-device/source/India/production claim.',production_ready=False)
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
    inputs += project_inputs(ROOT,go,env,['./cmd/maps-assets','./cmd/maps-public','./cmd/maps-edge']+(['./internal/releasepool'] if a.inspector else [])+(['./internal/terrain'] if a.terrain else []),report)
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
        reference=resolve(a.archive_report)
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
        mp,pp,ap,httpsp,cp,ep,pcp=[port() for _ in range(7)]
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['platforms']['linux/arm64'];report['martin_image']=image
        created=True;call('start-martin',['docker','run','--detach','--name',name,'--label','mapsservice.experience.run='+stamp,'--pull','never','--platform','linux/arm64','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--cap-drop','ALL','--security-opt','no-new-privileges:true','--publish',f'127.0.0.1:{mp}:3000','--mount','type=bind,src='+str(snapshot)+',dst=/snapshot,readonly',image,'--workers','2','--cache-size','16','/snapshot/basemap.mbtiles'])
        ready(f'http://127.0.0.1:{mp}/catalog')
        mapsurl=f'{scheme}://localhost:{httpsp}/maps/';tilejson=mapsurl+'public/'+revision+'/basemap.json'
        config=dict(directory=str(snapshot),public_url=mapsurl,martin_url=f'http://127.0.0.1:{mp}',live_fixtures=False);(runtime/'public.json').write_text(json.dumps(config))
        public=start('public',[runtime/'maps-public'],dict(MAPS_PUBLIC_CONFIG=str(runtime/'public.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{pp}'));ready(f'http://127.0.0.1:{pp}/maps/public/{revision}/schema.json',public)
        c=dict(directory=str(bundle),public_url=mapsurl,tilejson=tilejson);(runtime/'assets.json').write_text(json.dumps(c))
        assetrev=hashlib.sha256((bundle/'manifest.json').read_bytes()+('\n'+tilejson+'\n'+mapsurl).encode()).hexdigest();release=mapsurl+'assets/'+assetrev+'/release.json'
        asset=start('assets',[runtime/'maps-assets'],dict(MAPS_ASSETS_CONFIG=str(runtime/'assets.json'),MAPS_LISTEN_ADDR=f'127.0.0.1:{ap}'));ready(f'http://127.0.0.1:{ap}/maps/assets/{assetrev}/release.json',asset)
        call('local-certificate',['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',runtime/'server.key','-out',runtime/'server.crt','-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1'])
        if a.terrain:
            call('terrain-unit-race',[go,'test','-race','-count=1','-json','./internal/terrain'])
            call('build-terrain',[go,'test','-tags','integration','-c','-o',runtime/'terrain.test','./internal/terrain'],timeout=120)
            terrain_port=port();terrain_url=f'https://localhost:{cp}'+a.base+'api/v1/terrain/'
            terrain_config=dict(PublicURL=terrain_url,Listen=f'127.0.0.1:{terrain_port}',Ready=str(runtime/'terrain-ready'))
            if a.terrain_raster:
                d=json.loads(decision.read_text());m=json.loads((a.terrain_raster/'manifest.json').read_text())
                if d['decision']!='approved_bounded_local_use' or d['production_admitted'] or d['source_sha256']!=m['original_source_sha256'] or sha(a.terrain_raster/'raster.f32')!=m['data_sha256']:raise ValueError('actual_raster_decision_or_identity_refused')
                reference=json.loads(a.terrain_reference.read_text())
                if reference['source_sha256']!=m['original_source_sha256']:raise ValueError('wrong_original_TIFF_reference')
                actual=runtime/'actual-raster';actual.mkdir();shutil.copyfile(a.terrain_raster/'raster.f32',actual/'raster.f32')
                m['metadata']['attribution']='produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf'
                (actual/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');terrain_config.update(RasterDirectory=str(actual),ManifestSHA=sha(actual/'manifest.json'),DecisionPath=str(decision),DecisionSHA=sha(decision))
                shutil.copyfile(actual/'manifest.json',run/'actual-raster-manifest.json')
                env.update(MAPS_TERRAIN_ACTUAL='1',MAPS_TERRAIN_REFERENCE=str(a.terrain_reference))
            (runtime/'terrain.json').write_text(json.dumps(terrain_config))
            terrain=start('terrain',[runtime/'terrain.test','-test.v','-test.run','^TestTerrainBrowserFixture$','-test.timeout','540s'],dict(MAPS_TERRAIN_BROWSER_FIXTURE='owned-disposable',MAPS_TERRAIN_BROWSER_CONFIG=str(runtime/'terrain.json')))
            for _ in range(80):
                if (runtime/'terrain-ready').exists():break
                if terrain.poll() is not None:raise ValueError('terrain fixture exited')
                time.sleep(.1)
            else:raise ValueError('terrain fixture readiness timeout')
            env.update(VITE_TERRAIN_CAPABILITIES=terrain_url+'capabilities.json',MAPS_TERRAIN_FIXTURE=terrain_url+'fixture/admission')
            report['terrain_fixture']=dict(source='owned analytic hills',synthetic=True,actual_source_mounted=False,public_url=terrain_url,binary_sha256=sha(runtime/'terrain.test'))
            if a.terrain_raster:report['terrain_fixture'].update(source='user-approved bounded Bengaluru Copernicus DSM',synthetic=False,actual_source_mounted=True,source_sha256=d['source_sha256'],decision_sha256=sha(decision),raster_manifest_sha256=terrain_config['ManifestSHA'])
            report['scope']='Actual Go terrain admission/withdrawal/PNG transport and rendered main workspace under owned synthetic analytic heights. No real DEM/source admission, Java/private integration, original complete procedure or production acceptance.'
        if a.inspector:
            call('build-inspector',[go,'test','-tags','integration','-c','-o',runtime/'inspector.test','./internal/releasepool'],timeout=120)
            source_dir=reference.parent/'input'
            for item in ['source.osm','source-manifest.json','config.json']:
                report['inputs_sha256'][str((source_dir/item).relative_to(ROOT))]=sha(source_dir/item)
            acquired=runtime/'inspector-source';acquired.mkdir()
            source_manifest=json.loads((source_dir/'source-manifest.json').read_text())
            object_path=Path(source_manifest['original_object_uri'])
            if object_path.is_absolute() or '..' in object_path.parts or sha(source_dir/'source.osm')!=source_manifest['sha256']:raise ValueError('inspector original object binding')
            staged=acquired/object_path;staged.parent.mkdir(parents=True);shutil.copyfile(source_dir/'source.osm',staged)
            for item in ['source-manifest.json','config.json']:shutil.copyfile(source_dir/item,acquired/item)
            prior=(source_dir/'source.osm').read_text().replace('<node id="9"','<node id="6" lon="77.616" lat="12.977" version="1"><tag k="amenity" v="bench"/><tag k="name" v="Deleted fixture bench"/></node>\n<node id="9"')
            (acquired/'prior.osm').write_text(prior)
            prior_sha=sha(acquired/'prior.osm');prior_path=Path('data/originals/sha256')/prior_sha[:2]/prior_sha/'original';(acquired/prior_path).parent.mkdir(parents=True);shutil.copyfile(acquired/'prior.osm',acquired/prior_path)
            prior_manifest={**source_manifest,'sha256':prior_sha,'bytes':(acquired/'prior.osm').stat().st_size,'original_object_uri':str(prior_path)}
            (acquired/'prior-manifest.json').write_text(json.dumps(prior_manifest))
            report['inspector_source_staging']=dict(original_path=source_manifest['original_object_uri'],original_sha256=sha(staged),prior_sha256=sha(acquired/'prior.osm'),deleted_feature='osm:node:6',scope='Self-authored previous source adds one bench; current exact W01 source removes it. No prior native archive or source admission is inferred.')
            shutil.copytree(acquired,run/'inspector-source')
            fixture_port=port();fixture_base='/inspector/'
            fixture_config=dict(Snapshot=str(snapshot),Assets=str(bundle),Martin=f'http://127.0.0.1:{mp}',Origin=f'https://localhost:{cp}',Base=fixture_base,Source=str(acquired),Release=source['source_release'],Listen=f'127.0.0.1:{fixture_port}',Ready=str(run/'inspector-ready.json'))
            (runtime/'inspector.json').write_text(json.dumps(fixture_config))
            inspector=start('inspector',[runtime/'inspector.test','-test.v','-test.run','^TestFeatureInspectorBrowserFixture$','-test.timeout','600s'],dict(MAPS_INSPECTOR_FIXTURE='owned-disposable',MAPS_INSPECTOR_CONFIG=str(runtime/'inspector.json')))
            ready(f'http://127.0.0.1:{fixture_port}'+fixture_base+'v1/context',inspector)
            env.update(VITE_PUBLIC_RELEASE_BASE=f'https://localhost:{cp}'+fixture_base,MAPS_INSPECTOR_FIXTURE='owned-disposable',MAPS_INSPECTOR_TILE_REVISION=revision)
            report['scope']='Actual public React inspector over native pinned Martin MVT/map/assets and release coordinator, with canonical detail derived by the existing ingestion parser from the exact same source. Detail transport fixture is separate from actual PostGIS discovery proof. No Java authentication, actual India source, physical-device or production acceptance.'
            report['inspector_fixture']=dict(origin=f'https://localhost:{cp}',base=fixture_base,source=str(source_dir.relative_to(ROOT)),detail_backend='owned immutable source projection',product_discovery_store=False)
        env['VITE_PUBLIC_MAP_RELEASE']=release
        # The native area fixtures serve a fixed principal at the fixture session address, not the Java one.
        if a.area_url:env['VITE_MAPS_AUTH_MODE']='oidc-fixture'
        edge=start('edge',[runtime/'maps-edge'],dict(MAPS_LISTEN_ADDR=f'127.0.0.1:{ep}'));ready(f'http://127.0.0.1:{ep}/healthz',edge)
        call('client-typecheck',['npm','--prefix',ROOT/'apps/web','run','typecheck'])
        call('client-build',['node',ROOT/'apps/web/node_modules/vite/bin/vite.js','build',ROOT/'apps/web','--config',ROOT/'apps/web/vite.config.ts','--outDir',runtime/'web'])
        (run/'workspace-release.json').write_text(json.dumps(dict(release=release)))
        ingress=dict(workflowReplay=str(ROOT/'tests/fixtures/workflows/replay.json') if a.workflows else None,area=a.area_url,privateOverlays=a.private_areas,postal=a.postal_url,edge=f'http://127.0.0.1:{ep}',assets=f'http://127.0.0.1:{ap}',tiles=f'http://127.0.0.1:{pp}',mapsPort=httpsp,clientPort=cp,privateClientPort=pcp if a.workflows else None,base=a.base);ingress.update(terrain=f'http://127.0.0.1:{terrain_port}' if a.terrain else None);ingress.update(inspector=f'http://127.0.0.1:{fixture_port}' if a.inspector else None);ingress.update(voiceover=dict(offlineFlag=env['MAPS_VOICEOVER_OFFLINE_FLAG']) if a.voiceover else None);(runtime/'ingress.json').write_text(json.dumps(ingress))
        proxy=start('ingress',['node',pkg/'serve-workspace.mjs',runtime/'web',runtime/'ingress.json',runtime/'ready.json',runtime/'server.crt',runtime/'server.key']);ready(release,proxy)
        context=ssl.create_default_context(cafile=str(runtime/'server.crt'))
        def get(key,path,headers=None,method='GET',expected=200):
            conn=http.client.HTTPConnection('localhost',httpsp,timeout=6) if a.voiceover else http.client.HTTPSConnection('localhost',httpsp,timeout=6,context=context);conn.request(method,path,headers=headers or {});r=conn.getresponse();b=r.read(4*1024*1024+1);h={k.lower():v for k,v in r.getheaders()};status=r.status;conn.close()
            (run/(key+'.bin')).write_bytes(b);report['http'].append(dict(name=key,path=path,method=method,status=status,headers=h,sha256=sha(run/(key+'.bin'))))
            if status!=expected:raise ValueError(key+' unexpected HTTP '+str(status))
            return b,h
        prefix='/maps/assets/'+assetrev+'/'
        raw,_=get('release',prefix+'release.json');index=json.loads(raw)
        for n,f in index['files'].items():
            key='asset-'+n.replace('/','-');body,h=get(key,prefix+n,{'Origin':f'https://localhost:{cp}'})
            if hashlib.sha256(body).hexdigest()!=f['sha256'] or h['content-type']!=f['content_type'] or h['access-control-allow-origin']!='*' or 'access-control-allow-credentials'in h or 'immutable'not in h['cache-control']:raise ValueError('asset identity/header '+n)
            get(key+'-304',prefix+n,{'If-None-Match':h['etag']},expected=304)
        for n in ['catalog','../schema.json','fonts/unknown.ttf','glyphs/9984-10239.pbf','styles/streets.json?token=private']:
            get('denied-'+str(len(report['http'])),prefix+n,expected=404)
        get('write-denied',prefix+'release.json',method='POST',expected=405)
        get('preflight',prefix+'fonts/NotoSansKannada-Regular.ttf',{'Origin':f'https://localhost:{cp}','Access-Control-Request-Method':'GET'},method='OPTIONS',expected=204)
        get('credentials-denied',prefix+'release.json',{'Origin':'https://hostile.example','Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'authorization'},method='OPTIONS',expected=403)
        for query in ['role=admin','highways=primary%27%3BDROP%20TABLE','state=unknown','pois=true']:
            get('public-filter-denied-'+str(len(report['http'])),'/maps/public/'+revision+'/tiles/14/11723/7596.mvt?'+query,expected=404)
            get('public-api-filter-denied-'+str(len(report['http'])),'/maps/public/'+revision+'/schema.json?'+query,expected=404)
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
        env.update(MAPS_ASSET_CLIENT=f'{scheme}://localhost:{cp}'+a.base,MAPS_ASSET_ORIGIN=f'{scheme}://localhost:{httpsp}');env.update(MAPS_PRIVATE_CLIENT=f'{scheme}://localhost:{pcp}'+a.base)
        cli=pkg/'node_modules/@playwright/test/cli.js';argv=['node',cli,'test','--config',pkg/('terrain.config.ts' if a.terrain else 'privateareas.config.ts' if a.private_areas else 'areapublication.config.ts' if a.area_publication else 'roads.config.ts' if a.roads else 'voiceover.config.ts' if a.voiceover else 'compatibility.config.ts' if a.compatibility else 'workflows.config.ts' if a.workflows else 'metadata.config.ts' if a.metadata else 'savedareas.config.ts' if a.saved_areas else 'areas.config.ts' if a.area_url else 'postalexplorer.config.ts' if a.postal_url else 'mapexperience.config.ts')]
        for p in a.project or []:argv+=['--project',p]
        if a.grep:argv+=['--grep',a.grep]
        # Freeze the pinned runner's selected case identities before executing.
        # New loop variants must not silently outgrow a hard-coded test count.
        listed,_=call('browser-inventory',argv+['--list','--reporter=json'],timeout=30)
        from browser_inventory import cases,verify
        planned=json.loads(listed);report['planned_browser_cases']=cases(planned)
        report['planned_browser_inventory_sha256']=sha(run/'browser-inventory.stdout')
        _,code=call('browser',argv,timeout=1600 if a.voiceover else 890,required=False);result=json.loads((run/'playwright.json').read_text());report['stats']=result['stats']
        if code or result['stats'].get('unexpected') or result['stats'].get('skipped'):raise ValueError('browser inventory failed')
        report['verified_browser_case_count']=verify(planned,result)
        if a.terrain:report['scope']='Actual Go terrain admission/withdrawal/PNG transport and main workspace controls/pixels/style/overzoom with owned synthetic analytic heights. No actual DEM/source admission, Java/private workflow or full original procedure/production acceptance.'
        if a.terrain_raster:report['scope']='Actual bounded user-approved Bengaluru DSM source and native Go terrain/HTTP/workspace rendering; original TIFF independent pixel references and missing/withdrawn-source fences. Approval covers local fixture only, not production/national/surveyed accuracy or identity/gateway.'
        if a.roads:report['scope']='Rendered explicit road selection on actual routing-owned PostGIS store with the retained tiny native curved catalogue, fixed in-process principal and pinned public map assets. No live native computation per browser request, product identity, source/India/device/full-original/production acceptance.'
        if a.compatibility:report['scope']='Rendered client compatibility using actual isolated Go/PostGIS area/saved stores, native public asset serving and explicitly retained public search/postal/directions transport replay. Graphics/geolocation faults are platform injections. Five pinned desktop/emulated-mobile projects; no physical device, authenticated product, fresh native public routing, source/India/language expansion or production acceptance.'
        if a.voiceover:report['scope']='Real VoiceOver with the real Safari and Chrome on this Mac over plain HTTP. '+report['scope'].replace('Five pinned desktop/emulated-mobile projects; no','Spoken wording is judged only against approved.json; no')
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
        if a.terrain and not report['errors']:
            terrain_build=runtime/'terrain.test'
            if terrain_build.is_symlink() or not terrain_build.is_file() or terrain_build.stat().st_nlink!=1 or sha(terrain_build)!=report.get('terrain_fixture',{}).get('binary_sha256'):report['errors'].append('terrain owned executable identity changed')
            else:
                report['terrain_successful_build_cleanup']=dict(path=str(terrain_build.relative_to(ROOT)),sha256=sha(terrain_build),removed_after_owned_process_exit=True);terrain_build.unlink()
        if a.terrain_raster and not report['errors'] and (runtime/'actual-raster').is_dir():
            report['successful_actual_raster_copy_removed']=dict(data_sha256=sha(runtime/'actual-raster/raster.f32'),manifest_sha256=sha(runtime/'actual-raster/manifest.json'),bytes=(runtime/'actual-raster/raster.f32').stat().st_size)
            shutil.rmtree(runtime/'actual-raster')
        report.update(status='failed' if report['errors'] else 'ran' if a.voiceover else 'passed',finished_at_utc=now(),artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),stats=report.get('stats'),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())
