#!/usr/bin/env python3
"""Bounded native release-search adapter proof; reuse sealed tiny index once."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import run, install_cancellation

PRIOR = ROOT/'evidence/P11/dispatch-runs/20261020T142850.850673Z/report.json'
PREREQUISITES = ['P13/P13-W01', 'P09/P09-W01', 'P06/P06-W06',
                 'P11/P11-W01', 'P11/P11-W02', 'P11/P11-W03']
PACKAGES = ['releasesearch', 'discovery', 'searchindex', 'releasepool', 'releases']
IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-regressions',type=Path,help='Passed report with exact unchanged ordinary-regression inputs/command/artifacts')
    args=parser.parse_args()
    install_cancellation()
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/P13/search-adapter-runs'/stamp
    runtime = ROOT/'.tools/P13/search-adapter'/stamp
    out.mkdir(parents=True)
    runtime.mkdir(parents=True)
    results = out/'results'
    results.mkdir(mode=0o777)
    results.chmod(0o777)
    go = ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'), GOMAXPROCS='2')
    native = dict(env, GOOS='linux', GOARCH='arm64', CGO_ENABLED='0')
    started = time.monotonic()
    report = dict(status='failed', started_at_utc=now(), inputs_sha256={}, commands=[], errors=[],
                  prerequisites=[], cases_passed=[], production_ready=False,
                  engine_image=IMAGE, runtime_directory=str(runtime.relative_to(ROOT)),
                  scope='Unmounted bounded public search adapter over actual restored pinned Nominatim and PostGIS. Two read models share one native index and differ in supported coverage. Registry/graph/tile backends are labelled synthetic. No browser/product mounting, general multi-index host, source/India/device/operator/distributed/production acceptance.',
                  selection=dict(native='adapter root/subpath switch and faults; independent process/DB restart',
                                 ordinary_race=PACKAGES[1:], browser_executions=0, automatic_retries=0))
    report['command']=['python3','scripts/releasesearch/probe.py',*sys.argv[1:]]
    name = 'maps-release-search-'+secrets.token_hex(5)
    container_id = None
    originals = {n:sha(ROOT/n) for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']}
    checkpoint = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    active = {k:checkpoint[k] for k in ['active_release', 'active_resources']}

    def call(label, argv, timeout=90, custom=None, required=True):
        at, tick = now(), time.monotonic()
        argv = [str(x) for x in argv]
        try:
            p = run(argv, cwd=ROOT, env=custom or env, timeout=timeout)
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ''
            if isinstance(stdout, bytes): stdout = stdout.decode(errors='replace')
            stderr, code = 'bounded command timeout', 124
        (out/(label+'.stdout')).write_text(stdout)
        (out/(label+'.stderr')).write_text(stderr)
        report['commands'].append(dict(name=label, argv=argv, exit_code=code, started_at_utc=at,
                                       finished_at_utc=now(), elapsed_seconds=round(time.monotonic()-tick,3)))
        if code and required: raise RuntimeError(label+' failed; first output retained')
        return stdout, code

    def observe(p):
        p = p.resolve()
        n, h = str(p.relative_to(ROOT)), sha(p)
        if n in report['inputs_sha256'] and report['inputs_sha256'][n] != h:
            raise ValueError('Input drift during observation '+n)
        report['inputs_sha256'][n] = h
        snapshot=out/'sources'/(n+'.snapshot')
        if not snapshot.exists():
            snapshot.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,snapshot)
        if sha(snapshot)!=h: raise ValueError('Initial source snapshot drift '+n)

    try:
        # Use actual compiled dependency and embedded-SQL closure. The native
        # fixture also imports operator bootstrap/ingestion helpers via tests.
        raw, _ = call('dependency-closure', [go, 'list', '-tags', 'integration', '-deps', '-test', '-json',
                                           './internal/releasesearch'])
        decoder = json.JSONDecoder()
        while raw.strip():
            doc, end = decoder.raw_decode(raw.lstrip())
            raw = raw.lstrip()[end:]
            directory = Path(doc.get('Dir', '/'))
            if directory.is_relative_to(ROOT) and doc.get('Module', {}).get('Main'):
                for n in doc.get('GoFiles', [])+doc.get('TestGoFiles', [])+doc.get('EmbedFiles', []):
                    p = directory/n
                    if p.is_file(): observe(p)
        for package in PACKAGES[1:]:
            for p in (ROOT/'internal'/package).glob('*_test.go'):
                if not p.read_text().startswith('//go:build integration'): observe(p)
        for p in [Path(__file__), ROOT/'scripts/dev/owned_process.py', go, ROOT/'go.mod', ROOT/'go.sum',
                  ROOT/'scripts/searchindex/native.sh', ROOT/'scripts/discovery/native.py',
                  ROOT/'AGENTS.md', ROOT/'docs/testing/AUTOMATION.md', PRIOR]: observe(p)

        # The old report's only reused result is its sealed immutable index,
        # not its old discovery application/native acceptance.
        prior = json.loads(PRIOR.read_text())
        if prior.get('status') != 'passed': raise ValueError('Unpassed tiny index provenance')
        old = ROOT/prior['runtime_directory']
        for folder in ['candidate', 'acquired']:
            for p in (old/folder).rglob('*'):
                if p.is_file():
                    n = str(p.relative_to(old))
                    if sha(p) != prior['retained_files_sha256'].get(n):
                        raise ValueError('Retained fixture drift '+n)
                    observe(p)
        builder_dirs = ['internal/searchindex/', 'internal/ingestion/', 'cmd/maps-search-index/']
        builder_files = ['scripts/searchindex/native.sh', 'scripts/discovery/native.py',
                         'config/searchindex/candidate-v1.json', 'tests/fixtures/osm/config.json',
                         'tests/fixtures/discovery/owned.osm']
        for n, h in prior['inputs_sha256'].items():
            if n in builder_files or any(n.startswith(d) for d in builder_dirs):
                if sha(ROOT/n) != h: raise ValueError('Native builder provenance drift '+n)
                observe(ROOT/n)
        # The shared module files gained protobuf for the native road bridge.
        # Preserve/check both complete versions and the exact delta; establish
        # that it is outside the index builder's actual module closure.
        frozen = ROOT/'evidence/P11/frozen-regressions/20261020T144053.147401Z/_source'
        for n in ['go.mod','go.sum']:
            if sha(frozen/n)!=prior['inputs_sha256'][n]: raise ValueError('Historical module snapshot mismatch '+n)
            observe(frozen/n)
            old_lines=(frozen/n).read_text().splitlines()
            current_lines=(ROOT/n).read_text().splitlines()
            additional=[line for line in current_lines if line not in old_lines]
            removed=[line for line in old_lines if line not in current_lines]
            if removed or any(not line.strip().startswith('google.golang.org/protobuf v1.36.12') for line in additional):
                raise ValueError('Unreviewed module delta '+n)
            report.setdefault('index_builder_module_delta',{})[n]=dict(historical_sha256=sha(frozen/n),
                current_sha256=sha(ROOT/n),added_lines=additional,removed_lines=removed)
        raw,_=call('index-builder-dependencies',[go,'list','-deps','-json','./cmd/maps-search-index'])
        modules=set()
        while raw.strip():
            doc,end=decoder.raw_decode(raw.lstrip());raw=raw.lstrip()[end:]
            if doc.get('Module'): modules.add(doc['Module']['Path'])
        if 'google.golang.org/protobuf' in modules: raise ValueError('Added protobuf affects native index builder')
        report['index_builder_modules']=sorted(modules)
        report['sealed_index_reuse'] = dict(report=str(PRIOR.relative_to(ROOT)), report_sha256=sha(PRIOR),
            index_dump_sha256=sha(old/'candidate/index.dump'), tests_reused=0,
            decision='Reuse exact sealed tiny index bytes and checked builder/config/source provenance only; fresh adapter and native readiness below.')
        shutil.copytree(old/'candidate', runtime/'candidate')
        shutil.copytree(old/'acquired', runtime/'acquired')
        # Faults mutate database rows only, never the read-only candidate mount.
        for p in (runtime/'candidate').rglob('*'):
            if p.is_file(): p.chmod(0o444)

        for prerequisite in PREREQUISITES:
            p = ROOT/'evidence'/prerequisite/'manifest.json'
            before, doc = sha(p), json.loads(p.read_text())
            if doc.get('status') != 'passed': raise ValueError('Unpassed prerequisite '+prerequisite)
            overlap = {n:h for n,h in doc['inputs_sha256'].items() if n in report['inputs_sha256']}
            drift = [n for n,h in overlap.items() if report['inputs_sha256'][n] != h]
            if not overlap or drift: raise ValueError('Actual existing prerequisite source drift '+prerequisite+': '+str(drift))
            dest = out/'prerequisites'/prerequisite/'manifest.json'
            dest.parent.mkdir(parents=True)
            shutil.copyfile(p,dest)
            if sha(dest)!=before or sha(p)!=before: raise ValueError('Concurrent manifest drift '+prerequisite)
            report['prerequisites'].append(dict(path=str(p.relative_to(ROOT)),sha256=before,
                snapshot=str(dest.relative_to(out)), unchanged_existing_overlap=overlap,
                decision='Historical owning scope only. New files absent from historical closure are freshly tested. Broad concurrent route/web drift is not repaired or called full canonical reuse.'))

        race_command=[str(x) for x in [go,'test','-race','-count=1','-json','-timeout=60s',
                       *['./internal/'+p for p in PACKAGES[1:]]]]
        if args.reuse_regressions:
            previous=args.reuse_regressions.resolve()
            previous.relative_to(ROOT/'evidence/P13/search-adapter-runs')
            before=sha(previous)
            prior_race=json.loads(previous.read_text())
            excluded={'scripts/releasesearch/probe.py','internal/releasesearch/native_integration_test.go'}
            if prior_race.get('status')!='passed' or not prior_race.get('ordinary_race_methods'):
                raise ValueError('Unpassed ordinary regression reuse')
            old_inputs={n:h for n,h in prior_race['inputs_sha256'].items() if n not in excluded}
            current_inputs={n:h for n,h in report['inputs_sha256'].items() if n not in excluded}
            if old_inputs!=current_inputs: raise ValueError('Ordinary regression dependency closure differs')
            for n,h in prior_race['artifacts_sha256'].items():
                if sha(previous.parent/n)!=h: raise ValueError('Ordinary regression artifact drift '+n)
            command=next(c for c in prior_race['commands'] if c['name']=='scoped-race')
            if command['argv']!=race_command or command['exit_code']!=0:
                raise ValueError('Different/failed ordinary regression command')
            for suffix in ['stdout','stderr']:
                shutil.copyfile(previous.parent/('scoped-race.'+suffix),out/('scoped-race.'+suffix))
            shutil.copyfile(previous,out/'reused-race-report.json')
            if sha(previous)!=before or sha(out/'reused-race-report.json')!=before:
                raise ValueError('Concurrent ordinary reuse report drift')
            report['regression_reuse']=dict(report=str(previous.relative_to(ROOT)),sha256=before,
                command=command,methods=len(prior_race['ordinary_race_methods']),tests_executed_again=0,
                changed_inputs_outside_ordinary_scope=sorted(excluded),
                decision='Only new adapter test/runner differ; all four ordinary packages and complete existing dependency inputs/artifacts/command match. Native adapter/recovery run fresh.')
        else:
            call('scoped-race',race_command,timeout=100)
        call('integration-compile', [go, 'test', '-tags', 'integration', '-run', '^$',
                                    *['./internal/'+p for p in PACKAGES]], timeout=90)
        call('vet', [go, 'vet', '-tags', 'integration', *['./internal/'+p for p in PACKAGES]], timeout=90)
        call('build-native-test', [go,'test','-tags','integration','-c','-o',runtime/'search.test',
                                   './internal/releasesearch'],custom=native)
        report['binary_sha256'] = sha(runtime/'search.test')
        recipe = (ROOT/'scripts/searchindex/native.sh').read_text()
        original = 'exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1'
        if recipe.count(original)!=1: raise ValueError('Native recipe changed; review required')
        (runtime/'native.sh').write_text(recipe.replace(original,'exec runuser -u nominatim -- python3 /native.py'))
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):
            raise ValueError('Local Docker context required')
        args=['docker','run','--detach','--name',name,'--label','mapsservice.release.search.run='+stamp,
              '--platform','linux/arm64','--pull','never','--network','none','--memory','2g',
              '--memory-swap','2g','--cpus','1','--pids-limit','256','--shm-size','128m',
              '--security-opt','no-new-privileges','--env','MAPS_SEARCH_FIXTURE=owned-disposable',
              '--env','MAPS_DISCOVERY_FIXTURE=owned-disposable','--env','MAPS_RELEASE_SEARCH_FIXTURE=owned-disposable']
        for src,dst,ro in [(runtime/'candidate','/candidate',True),(runtime/'acquired','/acquired',True),
                           (results,'/results',False),(runtime/'search.test','/search.test',True),
                           (runtime/'native.sh','/native.sh',True),(ROOT/'scripts/discovery/native.py','/native.py',True)]:
            args+=['--mount','type=bind,src='+str(src)+',dst='+dst+(',readonly' if ro else '')]
        raw,_=call('start-engine',args+['--entrypoint','/bin/bash',IMAGE,'/native.sh','restore'])
        container_id=raw.strip()
        if len(container_id)!=64 or any(c not in '0123456789abcdef' for c in container_id):
            raise ValueError('Invalid owned container ID')
        waiter="import urllib.request,time\nfor i in range(100):\n try:\n  print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read().decode());break\n except OSError:time.sleep(.5)\nelse:raise RuntimeError('native unavailable')"
        call('wait-restored-engine',['docker','exec',container_id,'python3','-c',waiter],timeout=60)
        auth="from pathlib import Path;Path('/etc/postgresql/16/main/pg_hba.conf').write_text('local all all trust\\n')"
        call('owned-local-auth',['docker','exec',container_id,'python3','-c',auth])
        call('reload-local-auth',['docker','exec',container_id,'pg_ctlcluster','16','main','reload'])
        call('create-app-db',['docker','exec','--user','nominatim',container_id,'createdb','maps'])
        call('native-adapter',['docker','exec','--user','nominatim',container_id,'/search.test',
                                '-test.v','-test.run','^TestNativeReleaseSearch$','-test.timeout','155s'],timeout=165)
        call('stop-native-db',['docker','exec',container_id,'pg_ctlcluster','16','main','stop','--mode','fast'],timeout=20)
        call('stop-native-process',['docker','stop','--time','5',container_id],timeout=15)
        call('restart-native-process',['docker','start',container_id],timeout=15)
        call('wait-restarted-engine',['docker','exec',container_id,'python3','-c',waiter],timeout=60)
        call('native-recovery',['docker','exec','--user','nominatim',container_id,'/search.test',
                                 '-test.v','-test.run','^TestNativeReleaseSearchRecovery$','-test.timeout','90s'],timeout=100)
        for key in ['native-adapter','native-recovery']:
            raw=(out/(key+'.stdout')).read_text()
            if '--- FAIL:' in raw or '--- SKIP:' in raw or '\nPASS\n' not in raw:
                raise ValueError('Incomplete native inventory '+key)
            report['cases_passed'] += [line.strip().split(' (')[0][len('--- PASS: '):] for line in raw.splitlines() if line.strip().startswith('--- PASS: ')]
        events=[json.loads(line) for line in (out/'scoped-race.stdout').read_text().splitlines() if line.startswith('{')]
        if any(e['Action'] in ['fail','skip'] for e in events): raise ValueError('Ordinary race failure/skip')
        report['ordinary_race_methods']=[e['Package']+'/'+e['Test'] for e in events if e['Action']=='pass' and e.get('Test') and '/' not in e['Test']]
        if not report['ordinary_race_methods'] or len(report['cases_passed'])<15: raise ValueError('Missing inventory')
        report['status']='passed'
    except Exception as exc:
        report['errors'].append(type(exc).__name__+': '+str(exc))
        (out/'failure.txt').write_text(traceback.format_exc())
    finally:
        if container_id:
            owner,code=call('owned-label',['docker','inspect','--format','{{index .Config.Labels "mapsservice.release.search.run"}}',container_id],required=False)
            if not code and owner.strip()==stamp:
                call('engine-logs',['docker','logs',container_id],required=False)
                logs=(out/'engine-logs.stdout').read_text()+(out/'engine-logs.stderr').read_text()
                report['native_log_privacy_passed']=not any(s in logs for s in ['Meridian','/search?','/reverse?','77.6','12.98','private-canary'])
                if not report['native_log_privacy_passed']:
                    report['status']='failed';report['errors'].append('Native query/location log leak')
                call('resources',['docker','inspect','--format','{{json .HostConfig}}',container_id],required=False)
                call('peak-memory',['docker','exec',container_id,'cat','/sys/fs/cgroup/memory.peak'],required=False)
                call('native-versions',['docker','exec','--user','nominatim',container_id,'psql','-d','maps','-At','-c','SELECT version();SELECT PostGIS_Full_Version();'],required=False)
                _,cleanup_code=call('cleanup',['docker','rm','--force',container_id],required=False)
                if cleanup_code:
                    report['status']='failed';report['errors'].append('Owned container cleanup failed')
            else:
                report['status']='failed';report['errors'].append('Container ownership check unavailable; no deletion')
        current = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
        report['active_state_unchanged'] = all(current[k]==v for k,v in active.items())
        report['originals_unchanged'] = all(sha(ROOT/n)==h for n,h in originals.items())
        drift=[n for n,h in report['inputs_sha256'].items() if not (ROOT/n).is_file() or sha(ROOT/n)!=h]
        report['input_drift']=drift
        if drift or not report['originals_unchanged'] or not report['active_state_unchanged']:
            report['status']='failed';report['errors'].append('Input/source/active-state drift; original run retained')
        report['fixtures_sha256']={str(p.relative_to(runtime)):sha(p) for folder in ['candidate','acquired'] for p in (runtime/folder).rglob('*') if p.is_file()}
        report['finished_at_utc']=now()
        report['elapsed_seconds']=round(time.monotonic()-started,3)
        # Initial inert snapshots are never overwritten by later source drift.
        for n,h in report['inputs_sha256'].items():
            if sha(out/'sources'/(n+'.snapshot'))!=h:
                report['status']='failed';report['errors'].append('Snapshot drift '+n)
        report['observed_native_pass_events']=[]
        for key in ['native-adapter','native-recovery']:
            p=out/(key+'.stdout')
            if p.exists(): report['observed_native_pass_events'] += [line.strip().split(' (')[0][len('--- PASS: '):] for line in p.read_text().splitlines() if line.strip().startswith('--- PASS: ')]
        report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        if report['status']=='passed':
            manifest=dict(schema_version=1,id='P13-W03-search-adapter',status='passed',scope=report['scope'],
                command=report['command'],started_at_utc=report['started_at_utc'],
                finished_at_utc=report['finished_at_utc'],inputs_sha256=report['inputs_sha256'],
                artifacts=[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in out.rglob('*') if p.is_file()],
                limitations=['Bounded unmounted adapter; no product/browser/full-original acceptance.',
                    'One restored native index, two actual public read models with different coverage; no simultaneous distinct-index host.',
                    'Registry/graph/tile fixture adapters are synthetic; distributed/source/India/device/operator/production gates stay open.',
                    'Canonical prerequisite proofs and shared execution next actions are unchanged; exact existing source overlaps and fresh adapter results are separate.'])
            (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),
                             elapsed_seconds=report['elapsed_seconds'],native_events=len(report['cases_passed']),
                             race_methods=len(report.get('ordinary_race_methods',[])),errors=report['errors']),indent=2),flush=True)
    return report['status']!='passed'


if __name__=='__main__': raise SystemExit(main())
