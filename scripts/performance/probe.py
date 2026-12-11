#!/usr/bin/env python3
"""Run two bounded original diagnostic procedures without Java or a capacity claim."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, secrets, shutil, signal, socket, subprocess, sys, time, urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(ROOT/'scripts/publicmaps'))
from pack import pack
sys.path.insert(0,str(ROOT/'scripts/testing'))
from browser_inventory import verify
from go_closure import project_inputs

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def port():
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));return sock.getsockname()[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--archive-report',type=Path,default=Path('evidence/P06/archive-runs/20261027T075945.870167Z/build-a/report.json'));parser.add_argument('--reuse-prerequisites',type=Path);args=parser.parse_args()
    run=args.output.resolve();run.relative_to(ROOT);run.mkdir(parents=True,exist_ok=False)
    runtime=ROOT/'.tools/performance'/run.name;runtime.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(run),MAPS_PERFORMANCE_EVIDENCE=str(run/'load'))
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');commands=[];children=[];container=None
    report=dict(status='running',started_at_utc=now(),commands=commands,errors=[],production_ready=False,scope='P14-T002 real rendered local PMTiles accounting and P14-T008 actual isolated HTTP stall/generator validation. No rated Maps workload, Java, source, full unit or production acceptance.')
    def call(name,argv,timeout=120):
        started=time.monotonic();row=dict(name=name,argv=list(map(str,argv)),operation='performance_probe',stage=name,run_id=run.name,started_at_utc=now());commands.append(row)
        try:
            with (run/(name+'.stdout')).open('w') as out,(run/(name+'.stderr')).open('w') as err:
                process=owned_run(row['argv'],cwd=ROOT,env=env,stdout=out,stderr=err,timeout=timeout)
            row['exit_code']=process.returncode
        except subprocess.TimeoutExpired:row['exit_code']=124
        row.update(duration_seconds=time.monotonic()-started,finished_at_utc=now(),error_kind='none' if row['exit_code']==0 else 'command_failed')
        if row['exit_code']:raise ValueError(name+'_failed')
        return (run/(name+'.stdout')).read_text()
    def start(name,argv,extra=None):
        log=(run/(name+'.log')).open('w');child=subprocess.Popen(list(map(str,argv)),cwd=ROOT,env={**env,**(extra or {})},stdout=log,stderr=log,start_new_session=True);children.append((child,log));return child
    def ready(url,child=None):
        for _ in range(80):
            try:
                with urllib.request.urlopen(url,timeout=1) as response:
                    if response.status==200:return
            except OSError:pass
            if child and child.poll() is not None:raise ValueError('owned_service_exited')
            time.sleep(.1)
        raise ValueError('owned_service_readiness')
    install_cancellation()
    inputs=[Path(__file__),ROOT/'scripts/performance/open-arrival.mjs',ROOT/'scripts/performance/serve-accounting.mjs',ROOT/'tests/performance/load.test.mjs',ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/publicmaps/pack.py',ROOT/'scripts/testing/browser_inventory.py',ROOT/'scripts/testing/go_closure.py',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/technology/P02-candidates.json',ROOT/'pipelines/basemap/schema.v1.json',ROOT/'tests/e2e/accounting-vite.config.ts',ROOT/'tests/e2e/accounting.config.ts',ROOT/'tests/e2e/playwright.config.ts',ROOT/'tests/e2e/package-lock.json',ROOT/'apps/web/package-lock.json',*list((ROOT/'examples/tile-accounting').glob('*')),*list((ROOT/'tests/e2e/accounting').glob('*.ts'))]
    inputs+=project_inputs(ROOT,go,env,['./cmd/maps-public'],report)
    inputs += [ROOT/'apps/web/node_modules/maplibre-gl/dist'/name for name in ['maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs']]
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for path in inputs:
        target=run/'sources'/(str(path.relative_to(ROOT))+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
    try:
        report['versions']={name:call(name,argv).strip() for name,argv in [('node-version',['node','--version']),('go-version',[go,'version'])]}
        if report['versions']['node-version']!='v24.16.0' or 'go1.27.5' not in report['versions']['go-version']:raise ValueError('tool_pin')
        for name,base,expected in [('playwright',ROOT/'tests/e2e/node_modules/@playwright/test','1.64.1'),('maplibre',ROOT/'apps/web/node_modules/maplibre-gl','6.15.0')]:
            pkg=base/'package.json'
            if json.loads(pkg.read_text())['version']!=expected:raise ValueError('package_pin')
            report['inputs_sha256'][str(pkg.relative_to(ROOT))]=sha(pkg)
        reused=None
        if args.reuse_prerequisites:
            prior=args.reuse_prerequisites.resolve();prior.relative_to(ROOT);reused=json.loads(prior.read_text())
            # A failed browser launch does not invalidate completed child contracts.
            reused_inputs={name:digest for name,digest in reused['inputs_sha256'].items()
                           if name in ['go.mod','go.sum','scripts/performance/open-arrival.mjs','tests/performance/load.test.mjs','scripts/dev/owned_process.py']
                           or name.startswith(('internal/','cmd/','.tools/go/'))}
            for name,digest in reused_inputs.items():
                if sha(ROOT/name)!=digest:raise ValueError('reuse_input_drift')
            for name,digest in reused['artifacts_sha256'].items():
                if sha(prior.parent/name)!=digest:raise ValueError('reuse_artifact_drift')
            for stage in ['load-generator','native-race','build-public']:
                if not any(c.get('name')==stage and c.get('exit_code')==0 for c in reused['commands']):raise ValueError('reuse_child_not_passed')
            for path in (prior.parent/'load').glob('*.json'):
                target=run/'load'/path.name;target.parent.mkdir(exist_ok=True);shutil.copyfile(path,target)
            report['reused_prerequisites']=dict(report=str(prior.relative_to(ROOT)),sha256=sha(prior),stages=['load-generator','native-race','build-public'],inputs_sha256=reused_inputs,scope='Exact current child source/tool/artifact validation. Browser/fixtures/HTTP counters execute fresh; prior failed browser evidence is retained. Browser fixture changes do not invalidate these separate children.')
        else:call('load-generator',['node','--test','--test-concurrency=1','tests/performance/load.test.mjs'],30)
        report['load_cases']=sorted(path.stem for path in (run/'load').glob('*.json'))
        if report['load_cases']!=['cancel','failure-timeout','generator-late','stall']:raise ValueError('load_inventory')
        archive_report=args.archive_report.resolve();source=json.loads(archive_report.read_text());archive=archive_report.parent/'archive/basemap.mbtiles'
        if source['status']!='passed' or sha(archive)!=source['archive']['sha256'] or any(sha(ROOT/name)!=digest for name,digest in source['inputs_sha256'].items()):raise ValueError('stale_archive')
        report['inputs_sha256'].update({str(p.relative_to(ROOT)):sha(p) for p in [archive_report,archive]})
        snapshot=runtime/'snapshot';revision,_=pack(archive,ROOT/'pipelines/basemap/schema.v1.json',snapshot)
        report['packed_archive']={path.name:sha(path) for path in snapshot.iterdir() if path.is_file()}
        if reused:
            binary=ROOT/'.tools/performance'/args.reuse_prerequisites.resolve().parent.name/'maps-public'
            if sha(binary)!=reused['binary_sha256']:raise ValueError('reuse_binary_drift')
            shutil.copyfile(binary,runtime/'maps-public');(runtime/'maps-public').chmod(0o700)
        else:
            call('native-race',[go,'test','-race','-count=1','./internal/publicmaps'])
            call('build-public',[go,'build','-trimpath','-buildvcs=false','-o',runtime/'maps-public','./cmd/maps-public'])
        report['binary_sha256']=sha(runtime/'maps-public')
        before=call('docker-before',['docker','ps','--all','--quiet','--no-trunc']);report['resources_before']=before.splitlines()
        endpoint=call('docker-endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).strip()
        if not endpoint.startswith('unix://'):raise ValueError('local_docker_required')
        mp,pp,ep=port(),port(),port();container='maps-accounting-'+secrets.token_hex(5)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['platforms']['linux/arm64'];report['martin_image']=image
        call('martin',['docker','run','--detach','--name',container,'--label','mapsservice.performance.run='+run.name,'--pull','never','--platform','linux/arm64','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--cap-drop','ALL','--security-opt','no-new-privileges:true','--publish',f'127.0.0.1:{mp}:3000','--mount','type=bind,src='+str(snapshot)+',dst=/snapshot,readonly',image,'--workers','2','--cache-size','16','/snapshot/basemap.mbtiles'])
        ready(f'http://127.0.0.1:{mp}/catalog')
        config=runtime/'public.json';config.write_text(json.dumps(dict(directory=str(snapshot),public_url=f'http://127.0.0.1:{pp}/maps/',martin_url=f'http://127.0.0.1:{mp}',live_fixtures=False)))
        child=start('public',[runtime/'maps-public'],dict(MAPS_PUBLIC_CONFIG=str(config),MAPS_LISTEN_ADDR=f'127.0.0.1:{pp}'));ready(f'http://127.0.0.1:{pp}/maps/public/{revision}/schema.json',child)
        call('client-build',['node',ROOT/'apps/web/node_modules/vite/bin/vite.js','build','--config','tests/e2e/accounting-vite.config.ts','--outDir',runtime/'web'])
        manifest=json.loads((snapshot/'manifest.json').read_text());web_config=dict(archive='/archive',archive_bytes=(snapshot/'basemap.pmtiles').stat().st_size,expected={f"{t['z']}/{t['x']}/{t['y']}":t['sha256'] for t in manifest['tiles']})
        (runtime/'web/config.json').write_text(json.dumps(web_config));(run/'client-config.json').write_text(json.dumps(web_config))
        fixture=dict(directory=str(runtime/'web'),port=ep,origin=f'http://127.0.0.1:{pp}/maps/public/{revision}/basemap.pmtiles',counters=str(run/'counters.json'),audit=str(run/'ranges.jsonl'),ready=str(runtime/'ready.json'))
        (runtime/'edge.json').write_text(json.dumps(fixture));edge=start('edge',['node','scripts/performance/serve-accounting.mjs',runtime/'edge.json']);ready(f'http://127.0.0.1:{ep}/',edge)
        env.update(MAPS_ACCOUNTING_URL=f'http://127.0.0.1:{ep}/',MAPS_ACCOUNTING_COUNTERS=str(run/'counters.json'))
        pw=['node',ROOT/'tests/e2e/node_modules/@playwright/test/cli.js','test','--config','tests/e2e/accounting.config.ts','--project','chromium-desktop']
        call('browser-discovery',[*pw,'--list','--reporter=json']);planned=json.loads((run/'browser-discovery.stdout').read_text())
        call('browser',pw,90);observed=json.loads((run/'playwright.json').read_text());report['browser_cells']=verify(planned,observed)
        if report['browser_cells']!=1:raise ValueError('unexpected_browser_inventory')
        report['status']='passed'
    except BaseException as exc:
        report['status']='failed';report['errors'].append(type(exc).__name__);report['error_kind']='cancelled' if isinstance(exc,KeyboardInterrupt) else 'fixture_or_assertion_failed'
    finally:
        for child,log in reversed(children):
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGTERM)
                try:child.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
            log.close()
        if container:
            label=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "mapsservice.performance.run"}}',container],capture_output=True,text=True)
            if label.returncode==0 and label.stdout.strip()==run.name:
                cleanup=subprocess.run(['docker','rm','--force',container],capture_output=True,text=True);report['container_cleanup_exit']=cleanup.returncode
                if cleanup.returncode:report['status']='failed';report['errors'].append('owned_cleanup_failed')
        if 'resources_before' in report:
            after=subprocess.run(['docker','ps','--all','--quiet','--no-trunc'],capture_output=True,text=True);report['resources_after']=after.stdout.splitlines()
            if after.returncode or sorted(report['resources_before'])!=sorted(report['resources_after']):report['status']='failed';report['errors'].append('resource_inventory_changed')
        for name,digest in report['inputs_sha256'].items():
            if sha(ROOT/name)!=digest:report['status']='failed';report['errors'].append('input_drift')
        report['runtime_cleaned']=False
        if report['status']=='passed':shutil.rmtree(runtime);report['runtime_cleaned']=True
        report['finished_at_utc']=now();report['artifacts_sha256']={str(path.relative_to(run)):sha(path) for path in run.rglob('*') if path.is_file() and path.name!='report.json'}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str(run.relative_to(ROOT)),errors=report['errors'])));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())
