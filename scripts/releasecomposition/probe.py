#!/usr/bin/env python3
"""One bounded native graph/tile/search release-pool composition proof."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import socket
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/dev"))
sys.path.insert(0, str(ROOT / "scripts/implementation"))
from owned_process import install_cancellation, run as owned_run
from fixture_diagnostics import stage_event

PROFILE_REPORT = ROOT / "evidence/P09/profile-runs/20261025T023642.011845Z/report.json"
TILE_REPORT = ROOT / "evidence/P13/tile-adapter-runs/20261025T004609.421120Z/report.json"
SEARCH_REPORT = ROOT / "evidence/P13/search-adapter-runs/20261023T115331.300263Z/report.json"


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def require_report(path):
    doc = json.loads(path.read_text())
    if doc.get("status") != "passed":
        raise ValueError("unpassed retained prerequisite " + str(path.relative_to(ROOT)))
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', action='store_true')
    parser.add_argument('--startup', action='store_true', help='exercise normal maps-release startup and runtime browser discovery')
    parser.add_argument('--analyses', action='store_true', help='include separately supervised release-pinned analysis workers and prior/current product overlap')
    parser.add_argument('--base', choices=['/', '/maps-service/'], default='/')
    parser.add_argument('--project', action='append', choices=['chromium-desktop', 'firefox-desktop'])
    args = parser.parse_args()
    if args.analyses and not args.startup:
        parser.error('--analyses requires --startup')
    if args.startup:
        args.workspace = True
    if args.project and not args.workspace:
        parser.error('--project requires --workspace')
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    out = ROOT / "evidence/P13/release-composition-runs" / stamp
    runtime = ROOT / ".tools/P13/release-composition" / stamp
    out.mkdir(parents=True)
    runtime.mkdir(parents=True)
    install_cancellation()
    go = ROOT / ".tools/go/go1.27.2-darwin-arm64/go/bin/go"
    env = dict(os.environ, GOTOOLCHAIN="local", GOTELEMETRY="off", GOFLAGS="-mod=readonly",
               GOPATH=str(ROOT / ".tools/go-path"), GOCACHE=str(ROOT / ".tools/go-cache"), GOMAXPROCS="2")
    native_env = dict(env, CGO_ENABLED="0", GOOS="linux", GOARCH="arm64")
    projects = args.project or ['chromium-desktop', 'firefox-desktop']
    env.update(PLAYWRIGHT_BROWSERS_PATH=str(ROOT / '.tools/playwright-browsers'),
               npm_config_cache=str(ROOT / '.tools/npm-cache'), MAPS_E2E_RUN_DIR=str(out))
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        browser_port = listener.getsockname()[1]
    origin = 'http://127.0.0.1:' + str(browser_port)
    assets = runtime / 'assets'
    profile = require_report(PROFILE_REPORT)
    tiles = require_report(TILE_REPORT)
    search = require_report(SEARCH_REPORT)
    profile_runtime = ROOT / profile["runtime_directory"]
    search_runtime = ROOT / search["runtime_directory"]
    tile_fixture = TILE_REPORT.parent / "fixtures"
    report = {
        "status": "failed", "run_id": stamp, "started_at_utc": now(), "commands": [], "errors": [],
        "inputs_sha256": {}, "prerequisites": [], "cases_passed": [], "production_ready": False,
        "scope": "One unmounted release-pool pin through actual retained Valhalla/profile-corpus/PostGIS, Martin/PMTiles/assets and restored Nominatim/PostGIS search. The complete manifest is synthetic and non-adapter descriptors are inert fixture records; this is neither source admission/cross-source compatibility nor product/browser/India/operator/device/distributed/production acceptance.",
        "selection": {"native": "one whole release context plus actual tile/search/directions projection and all-service admission revocation", "ordinary_race": ["releasepool", "releasegraph"], "browser_executions": 0, "automatic_retries": 0},
    }
    owned = []
    workspace_child = None
    workspace_log = None
    started = time.monotonic()

    def call(name, argv, timeout=120, required=True, custom=None):
        began, clock = now(), time.monotonic()
        if stage_event(out, stamp, name, "started", operation="release_composition_fixture"):
            report["errors"].append("diagnostic-start:" + name)
        try:
            completed = owned_run([str(x) for x in argv], cwd=ROOT, env=custom or env, timeout=timeout, grace=12)
            stdout, stderr, code = completed.stdout, completed.stderr, completed.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr, code = "bounded command timeout", 124
        (out / (name + ".stdout")).write_text(stdout)
        (out / (name + ".stderr")).write_text(stderr)
        report["commands"].append({"name": name, "argv": [str(x) for x in argv], "exit_code": code, "started_at_utc": began, "finished_at_utc": now(), "elapsed_seconds": round(time.monotonic() - clock, 3)})
        if stage_event(out, stamp, name, "completed", operation="release_composition_fixture", exit_code=code, elapsed_seconds=time.monotonic() - clock, error_kind="none" if code == 0 else "deadline_exceeded" if code == 124 else "command_failed"):
            report["errors"].append("diagnostic-complete:" + name)
        if code and required:
            raise RuntimeError(name + " failed; first output retained")
        return stdout, code

    def observe(path):
        path = path.resolve()
        relative = str(path.relative_to(ROOT))
        digest = sha(path)
        if relative in report["inputs_sha256"] and report["inputs_sha256"][relative] != digest:
            raise ValueError("input drift while observing " + relative)
        report["inputs_sha256"][relative] = digest
        snapshot = out / "sources" / (relative + ".snapshot")
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        if not snapshot.exists():
            shutil.copyfile(path, snapshot)
        if sha(snapshot) != digest:
            raise ValueError("source snapshot drift " + relative)

    def checked_files(base, hashes, names):
        for name in names:
            if name not in hashes:
                raise ValueError("retained fixture hash absent " + name)
            path = base / name
            if not path.is_file() or sha(path) != hashes[name]:
                raise ValueError("retained fixture drift " + str(path.relative_to(ROOT)))

    try:
        for item in [Path(__file__), ROOT / "scripts/dev/owned_process.py", ROOT / "scripts/implementation/fixture_diagnostics.py", go, ROOT / "go.mod", ROOT / "go.sum", ROOT / "AGENTS.md", ROOT / "docs/testing/AUTOMATION.md", ROOT / "scripts/searchindex/native.sh", ROOT / "scripts/discovery/native.py"]:
            observe(item)
        raw, _ = call("dependency-closure", [go, "list", "-tags", "integration", "-deps", "-test", "-json", "./internal/releasepool"])
        decoder = json.JSONDecoder()
        while raw.strip():
            doc, end = decoder.raw_decode(raw.lstrip())
            raw = raw.lstrip()[end:]
            directory = Path(doc.get("Dir", "/"))
            if directory.is_relative_to(ROOT) and doc.get("Module", {}).get("Main"):
                for name in doc.get("GoFiles", []) + doc.get("TestGoFiles", []) + doc.get("EmbedFiles", []):
                    path = directory / name
                    if path.is_file():
                        observe(path)
        for folder in ["internal/releasepool", "internal/releasegraph", "internal/releasetiles", "internal/releasesearch", "internal/releases", "internal/routing", "internal/routinggraph", "internal/discovery", "internal/searchindex", "internal/ingestion", "internal/publicmaps", "internal/mapassets", "internal/platform/database"]:
            for path in (ROOT / folder).rglob("*.go"):
                observe(path)

        if args.workspace:
            report['scope'] = 'Opt-in React workspace rendering actual tiny Martin MVT/glyph/sprite/assets, live restored Nominatim/PostGIS search and Valhalla/profile-certified directions through one release-pool pin. Synthetic complete manifest/source fixture; no source admission, cross-source compatibility, default activation, postal/private/identity, India/distributed/operator/device/production or whole-unit acceptance.'
            report['selection'].update(browser_executions=len(projects), projects=projects, base=args.base)
            for folder in ['apps/web/src', 'tests/e2e/releasepool']:
                for path in (ROOT / folder).rglob('*'):
                    if path.is_file():
                        observe(path)
            for name in ['apps/web/package.json', 'apps/web/package-lock.json', 'apps/web/vite.config.ts', 'apps/web/tsconfig.json', 'apps/web/index.html', 'scripts/dev/maplibre-assets.mjs', 'tests/e2e/package.json', 'tests/e2e/package-lock.json', 'tests/e2e/playwright.config.ts', 'tests/e2e/release-workspace-live.config.ts']:
                observe(ROOT / name)
            for name, argv, expected in [('go-version', [go, 'version'], 'go1.27.2'), ('node-version', ['node', '--version'], 'v24.16.0'), ('npm-version', ['npm', '--version'], '11.13.0')]:
                stdout, _ = call(name, argv)
                if expected not in stdout:
                    raise ValueError('pinned tool mismatch ' + name)
            package = ROOT / 'apps/web'
            e2e = ROOT / 'tests/e2e'
            for folder in [package, e2e]:
                if not (folder / 'node_modules').exists():
                    call('install-' + folder.name, ['npm', '--prefix', folder, 'ci', '--ignore-scripts', '--no-audit', '--no-fund'])
            for folder, names in [(package, ['typescript', 'maplibre-gl', 'vite', 'react', 'react-dom']), (e2e, ['@playwright/test', 'pngjs'])]:
                declared = json.loads((folder / 'package.json').read_text())
                for name in names:
                    installed = folder / 'node_modules' / name / 'package.json'
                    if json.loads(installed.read_text())['version'] != {**declared.get('dependencies', {}), **declared.get('devDependencies', {})}[name]:
                        raise ValueError('pinned package mismatch ' + name)
                    observe(installed)
            env.update(MAPS_PUBLIC_BASE=args.base, MAPS_POOL_BASE=args.base, MAPS_POOL_BROWSER_ORIGIN=origin)
            if args.startup:
                env.pop('VITE_PUBLIC_RELEASE_BASE', None)
                env.pop('VITE_PUBLIC_MAP_RELEASE', None)
                env.update(MAPS_POOL_BASE=args.base+'api/v1/release/', MAPS_POOL_UI_BASE=args.base, MAPS_RELEASE_STARTUP='owned-disposable')
                report['scope'] = 'Normal separately compiled maps-release process reconstructs a durable synthetic admitted publication, warms actual native graph/tile/search, refuses missing publication and descriptor mismatch, restarts without publication writes and serves the ordinary browser build using runtime discovery. Existing live root/subpath controls, pixels, revocation and credential assertions remain. No source admission, India/production, private/session, distributed retention or whole-unit acceptance.'
                report['selection']['startup'] = True
            else:
                env.update(VITE_PUBLIC_RELEASE_BASE=args.base)
            call('workspace-typecheck', ['npm', '--prefix', package, 'run', 'typecheck'])
            call('workspace-build', ['node', package / 'node_modules/vite/bin/vite.js', 'build', package, '--config', package / 'vite.config.ts', '--outDir', assets])
            report['workspace_build_sha256'] = {str(p.relative_to(assets)): sha(p) for p in assets.rglob('*') if p.is_file()}
            cli = e2e / 'node_modules/@playwright/test/cli.js'
            browsers = e2e / 'node_modules/playwright-core/browsers.json'
            observe(browsers)
            report['browser_revisions'] = json.loads(browsers.read_text())
            call('pinned-browser-install', ['node', cli, 'install', *sorted({p.split('-')[0] for p in projects})], timeout=240)

        checked_files(profile_runtime, profile["candidate_files_sha256"], ["g4/manifest.json", "g4/profile.json", "g4/valhalla.json", "corpus.json", "coverage/directory-manifest.json", "coverage/boundaries-manifest.json", "coverage/coverage-manifest.json"])
        if sha(profile_runtime / "maps-graph") != profile["binary_sha256"]["maps-graph"]:
            raise ValueError("retained graph host binary drift")
        checked_files(TILE_REPORT.parent, tiles["artifacts_sha256"], ["fixtures/snapshot/manifest.json", "fixtures/snapshot/schema.json", "fixtures/snapshot/basemap.mbtiles", "fixtures/snapshot/basemap.pmtiles", "fixtures/assets/manifest.json", "fixtures/assets/schema.json", "fixtures/assets/styles/streets.json"])
        checked_files(search_runtime, search["fixtures_sha256"], ["candidate/manifest.json", "candidate/index.dump", "candidate/source.osm", "acquired/source-manifest.json", "acquired/osm-config.json"])
        for source in [PROFILE_REPORT, TILE_REPORT, SEARCH_REPORT]:
            before = sha(source)
            destination = out / "prerequisites" / source.parent.parent.name / source.parent.name / "report.json"
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            if sha(source) != before or sha(destination) != before:
                raise ValueError("prerequisite report changed while copying")
            report["prerequisites"].append({"path": str(source.relative_to(ROOT)), "sha256": before, "snapshot": str(destination.relative_to(out)), "reuse": "Read-only verified fixture bytes only; the cross-adapter pool composition below is freshly executed."})

        call("focused-race", [go, "test", "-race", "-count=1", "-timeout=75s", "./internal/releasepool", "./internal/releasegraph", "./internal/releasestartup"], timeout=90)
        call("integration-compile", [go, "test", "-tags", "integration", "-run", "^$", "-count=1", "-timeout=90s", "./internal/releasepool"], timeout=105)
        call("vet", [go, "vet", "-tags", "integration", "./internal/releasepool"], timeout=105)
        binary = runtime / "composition.test"
        call("build-native-test", [go, "test", "-tags", "integration", "-c", "-o", binary, "./internal/releasepool"], timeout=105, custom=native_env)
        report["binary_sha256"] = sha(binary)
        if args.startup:
            product = runtime / 'maps-release'
            call('build-product', [go, 'build', '-o', product, './cmd/maps-release'], timeout=105, custom=native_env)
            report['product_binary_sha256'] = sha(product)
            if args.analyses:
                prior_report = ROOT / ('evidence/P13/release-composition-runs/' + ('20261026T003301.987479Z' if args.base=='/' else '20261026T003532.848409Z') + '/report.json')
                prior_doc = require_report(prior_report)
                builds = [x for x in prior_doc['commands'] if x['name'] == 'build-product' and x['exit_code'] == 0]
                if len(builds) != 1:
                    raise ValueError('prior product build identity unavailable')
                prior_product = Path(builds[0]['argv'][3])
                if sha(prior_product) != prior_doc['product_binary_sha256'] or sha(prior_product) == sha(product):
                    raise ValueError('prior/current binary identity invalid')
                observe(prior_report)
                observe(prior_product)
                report['prior_product_binary_sha256'] = sha(prior_product)
                prior_builds = [x for x in prior_doc['commands'] if x['name']=='workspace-build' and x['exit_code']==0]
                if len(prior_builds)!=1: raise ValueError('prior browser build identity unavailable')
                prior_assets=Path(prior_builds[0]['argv'][-1])
                for n,h in prior_doc['workspace_build_sha256'].items():
                    if sha(prior_assets/n)!=h: raise ValueError('prior browser build drift')
                    observe(prior_assets/n)
                report['prior_workspace_build_sha256']=prior_doc['workspace_build_sha256']

        endpoint, _ = call("local-docker", ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"])
        if not endpoint.strip().startswith("unix://") or os.environ.get("DOCKER_HOST") or os.environ.get("DOCKER_CONTEXT"):
            raise ValueError("local Unix Docker context required")
        prefix = "maps-release-composition-" + secrets.token_hex(5)
        label = "mapsservice.release.composition.run=" + stamp
        network = prefix + "-net"
        call("network", ["docker", "network", "create", "--internal", "--label", label, network])
        owned.append(("network", network))
        graph_name, martin_name, search_name = prefix + "-graph", prefix + "-martin", prefix + "-search"
        graph_image, martin_image, search_image = profile["engine_image"], tiles["martin_image"], search["engine_image"]
        graph_args = ["docker", "run", "--detach", "--name", graph_name, "--label", label, "--network", network, "--platform", "linux/arm64", "--pull", "never", "--read-only", "--memory", "512m", "--memory-swap", "512m", "--cpus", "1", "--pids-limit", "128", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--tmpfs", "/tmp:rw,size=32m", "--mount", "type=bind,src=" + str(profile_runtime / "g4") + ",dst=/data,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "maps-graph") + ",dst=/maps-graph,readonly", graph_image, "/maps-graph", "serve", "--root", "/data", "--listen", "0.0.0.0:8792"]
        call("start-graph", graph_args)
        owned.append(("container", graph_name))
        if args.analyses:
            memory, _ = call('analysis-docker-memory', ['docker', 'info', '--format', '{{.MemTotal}}'])
            if int(memory) < 6_000_000_000:
                raise ValueError('combined fixture requires measured 6 GB Docker memory')
            for worker in ['matrix', 'isochrones', 'match', 'optimise']:
                name = prefix + '-' + worker
                argv = list(graph_args)
                argv[argv.index('--name') + 1] = name
                call('start-' + worker, argv)
                owned.append(('container', name))
                ready = "import sys,time,urllib.request\nfor _ in range(80):\n try: urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=2).read();break\n except OSError: time.sleep(.25)\nelse: raise RuntimeError('analysis worker unavailable')"
                call('wait-' + worker, ['docker', 'run', '--rm', '--network', network, '--platform', 'linux/arm64', '--memory', '128m', graph_image, 'python3', '-c', ready, name], timeout=30)
        martin_args = ["docker", "run", "--detach", "--name", martin_name, "--label", label, "--network", network, "--platform", "linux/arm64", "--pull", "never", "--read-only", "--memory", "256m", "--memory-swap", "256m", "--cpus", "1", "--pids-limit", "96", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--mount", "type=bind,src=" + str(tile_fixture / "snapshot") + ",dst=/snapshot,readonly", martin_image, "--workers", "2", "--cache-size", "16", "/snapshot/basemap.mbtiles"]
        call("start-martin", martin_args)
        owned.append(("container", martin_name))
        waiter = "import sys,time,urllib.request\nfor _ in range(80):\n try:\n  urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=2).read();urllib.request.urlopen('http://'+sys.argv[2]+':3000/catalog',timeout=2).read();break\n except OSError: time.sleep(.25)\nelse: raise RuntimeError('graph or martin unavailable')"
        call("wait-graph-martin", ["docker", "run", "--rm", "--network", network, "--platform", "linux/arm64", "--memory", "128m", graph_image, "python3", "-c", waiter, graph_name, martin_name], timeout=30)

        recipe = (ROOT / "scripts/searchindex/native.sh").read_text()
        original = "exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1"
        if recipe.count(original) != 1:
            raise ValueError("unreviewed native search recipe")
        native_script = runtime / "native.sh"
        native_script.write_text(recipe.replace(original, "exec runuser -u nominatim -- python3 /native.py"))
        search_args = ["docker", "run", "--detach", "--name", search_name, "--label", label, "--network", network, "--platform", "linux/arm64", "--pull", "never", "--memory", "2g", "--memory-swap", "2g", "--cpus", "1", "--pids-limit", "256", "--shm-size", "128m", "--security-opt", "no-new-privileges", "--env", "MAPS_SEARCH_FIXTURE=owned-disposable", "--env", "MAPS_DISCOVERY_FIXTURE=owned-disposable", "--env", "MAPS_RELEASE_SEARCH_FIXTURE=owned-disposable", "--env", "MAPS_RELEASE_COMPOSITION_FIXTURE=owned-disposable", "--env", "MAPS_RELEASE_COMPOSITION_GRAPH=http://" + graph_name + ":8002", "--env", "MAPS_RELEASE_COMPOSITION_MARTIN=http://" + martin_name + ":3000", "--mount", "type=bind,src=" + str(search_runtime / "candidate") + ",dst=/candidate,readonly", "--mount", "type=bind,src=" + str(search_runtime / "acquired") + ",dst=/acquired,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "g4") + ",dst=/graphs/g4,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "corpus.json") + ",dst=/graphs/corpus.json,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "coverage") + ",dst=/coverage,readonly", "--mount", "type=bind,src=" + str(tile_fixture / "snapshot") + ",dst=/tiles/snapshot,readonly", "--mount", "type=bind,src=" + str(tile_fixture / "assets") + ",dst=/tiles/assets,readonly", "--mount", "type=bind,src=" + str(binary) + ",dst=/composition.test,readonly", "--mount", "type=bind,src=" + str(native_script) + ",dst=/native.sh,readonly", "--mount", "type=bind,src=" + str(ROOT / "scripts/discovery/native.py") + ",dst=/native.py,readonly", "--entrypoint", "/bin/bash", search_image, "/native.sh", "restore"]
        if args.workspace:
            ingress = prefix + '-ingress'
            call('workspace-ingress-network', ['docker', 'network', 'create', '--label', label, ingress])
            owned.append(('network', ingress))
            search_args[search_args.index('--network') + 1] = ingress
            search_args[2:2] = ['--publish', '127.0.0.1:' + str(browser_port) + ':8781', '--env', 'MAPS_RELEASE_WORKSPACE=owned-disposable', '--env', 'MAPS_RELEASE_WORKSPACE_ORIGIN=' + origin, '--env', 'MAPS_POOL_BASE=' + args.base, '--env', 'MAPS_RELEASE_WORKSPACE_ASSETS=/workspace-assets', '--mount', 'type=bind,src=' + str(assets) + ',dst=/workspace-assets,readonly']
            if args.startup:
                offset = search_args.index('MAPS_POOL_BASE='+args.base)
                search_args[offset] = 'MAPS_POOL_BASE='+args.base+'api/v1/release/'
                search_args[2:2] = ['--env', 'MAPS_RELEASE_STARTUP=owned-disposable', '--env', 'MAPS_POOL_UI_BASE='+args.base, '--mount', 'type=bind,src='+str(product)+',dst=/maps-release,readonly']
                if args.analyses:
                    search_args[2:2] = ['--env', 'MAPS_RELEASE_ANALYSIS_PREFIX='+prefix, '--mount', 'type=bind,src='+str(prior_product)+',dst=/maps-release-prior,readonly', '--mount','type=bind,src='+str(prior_assets)+',dst=/prior-workspace-assets,readonly']
        call("start-search", search_args, timeout=45)
        owned.append(("container", search_name))
        if args.workspace:
            call('workspace-internal-network', ['docker', 'network', 'connect', network, search_name])
            bindings, _ = call('workspace-loopback-binding', ['docker', 'inspect', '--format', '{{json .NetworkSettings.Ports}}', search_name])
            if json.loads(bindings).get('8781/tcp') != [{'HostIp': '127.0.0.1', 'HostPort': str(browser_port)}]:
                raise ValueError('missing exact owned loopback workspace binding')
        search_wait = "import urllib.request,time\nfor _ in range(100):\n try:\n  urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read();break\n except OSError: time.sleep(.5)\nelse: raise RuntimeError('search unavailable')"
        call("wait-search", ["docker", "exec", search_name, "python3", "-c", search_wait], timeout=65)
        call("local-auth", ["docker", "exec", search_name, "python3", "-c", "from pathlib import Path;Path('/etc/postgresql/16/main/pg_hba.conf').write_text('local all all trust\\n')"])
        call("reload-auth", ["docker", "exec", search_name, "pg_ctlcluster", "16", "main", "reload"])
        call("create-app-db", ["docker", "exec", "--user", "nominatim", search_name, "createdb", "maps"])
        call("probe-graph-supervisor-from-search", ["docker", "exec", "--user", "nominatim", search_name, "python3", "-c", "import os,urllib.request;u=os.environ['MAPS_RELEASE_COMPOSITION_GRAPH'].replace(':8002', ':8792')+'/readyz';r=urllib.request.urlopen(u,timeout=3);assert r.status==200"], timeout=10)
        call("probe-graph-engine-from-search", ["docker", "exec", "--user", "nominatim", search_name, "python3", "-c", "import os,json,urllib.request;u=os.environ['MAPS_RELEASE_COMPOSITION_GRAPH']+'/status';r=urllib.request.urlopen(urllib.request.Request(u,data=b'{\\\"verbose\\\":true}',headers={'Content-Type':'application/json'}),timeout=3);v=json.load(r);assert r.status==200 and v.get('version')=='3.9.1' and v.get('has_tiles') is True"], timeout=10)
        if args.workspace:
            native_argv = ['docker', 'exec', '--user', 'nominatim', search_name, '/composition.test', '-test.v', '-test.run', '^TestNativeReleaseComposition$', '-test.timeout', '9m']
            workspace_log = (out / 'native-composition.stdout').open('w')
            workspace_child = subprocess.Popen(native_argv, cwd=ROOT, env=env, stdout=workspace_log, stderr=workspace_log, start_new_session=True)
            report['commands'].append(dict(name='owned-live-workspace', argv=native_argv, owned_pid=workspace_child.pid))
            readiness = time.monotonic()
            readiness_limit = 150 if args.startup else 90
            stage_event(out, stamp, 'workspace_readiness', 'started', operation='release_composition_fixture')
            while time.monotonic() - readiness < readiness_limit:
                if workspace_child.poll() is not None:
                    raise ValueError('native workspace exited before ready')
                try:
                    with urllib.request.urlopen(origin + args.base, timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(.1)
            else:
                stage_event(out, stamp, 'workspace_readiness', 'completed', operation='release_composition_fixture', elapsed_seconds=time.monotonic()-readiness, error_kind='deadline_exceeded')
                raise ValueError('native workspace readiness deadline')
            stage_event(out, stamp, 'workspace_readiness', 'completed', operation='release_composition_fixture', elapsed_seconds=time.monotonic()-readiness, error_kind='none')
            argv = ['node', cli, 'test', '--config', e2e / 'release-workspace-live.config.ts']
            for project in projects:
                argv += ['--project', project]
            call('workspace-browser', argv, timeout=270)
            stats = json.loads((out / 'playwright.json').read_text())['stats']
            report['stats'] = stats
            if stats['expected'] != len(projects) or any(stats.get(k) for k in ['unexpected', 'skipped', 'flaky']):
                raise ValueError('incomplete live browser inventory')
            if args.analyses:
                urllib.request.urlopen(urllib.request.Request(origin+'/_fixture/application?version=prior',method='POST'),timeout=3).close()
                prior_out=out/'prior-browser';prior_out.mkdir()
                prior_env=dict(env,MAPS_E2E_RUN_DIR=str(prior_out))
                call('prior-workspace-browser',argv,timeout=270,custom=prior_env)
                prior_stats=json.loads((prior_out/'playwright.json').read_text())['stats']
                if prior_stats['expected']!=len(projects) or any(prior_stats.get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('incomplete prior browser inventory')
                report['prior_stats']=prior_stats
                report['selection']['browser_executions']=len(projects)*2
                urllib.request.urlopen(urllib.request.Request(origin+'/_fixture/application?version=current',method='POST'),timeout=3).close()
            urllib.request.urlopen(urllib.request.Request(origin + '/_fixture/stop', method='POST'), timeout=3).close()
            workspace_child.wait(timeout=10)
            workspace_log.close()
            if workspace_child.returncode:
                raise ValueError('native workspace inventory failed')
            rows = [json.loads(line) for line in (out / 'native-composition.stdout').read_text().splitlines() if line.startswith('{"authorization_present":')]
            public = [row for row in rows if row['public']]
            if not public or any(row['cookie_present'] or row['authorization_present'] for row in public) or not any(row['script'] and row['cookie_present'] for row in rows):
                raise ValueError('live server ingress credential inventory failed')
            report['raw_ingress_credential_check'] = dict(public_requests=len(public), public_credentials=0, client_canary_seen=True)
        else:
            call("native-composition", ["docker", "exec", "--user", "nominatim", search_name, "/composition.test", "-test.v", "-test.run", "^TestNativeReleaseComposition$", "-test.timeout", "90s"], timeout=105)
        native_stdout = (out / "native-composition.stdout").read_text()
        if "--- PASS: TestNativeReleaseComposition (" not in native_stdout or "--- FAIL:" in native_stdout or "--- SKIP:" in native_stdout:
            raise ValueError("incomplete native composition inventory")
        report["cases_passed"] = [line.strip().split(" (")[0][len("--- PASS: "):] for line in native_stdout.splitlines() if line.strip().startswith("--- PASS: ")]
        report["status"] = "passed"
    except Exception as exc:
        report["errors"].append(type(exc).__name__ + ": " + str(exc))
    finally:
        if workspace_child is not None and workspace_child.poll() is None:
            try:
                urllib.request.urlopen(urllib.request.Request(origin + '/_fixture/stop', method='POST'), timeout=3).close()
                workspace_child.wait(timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                pass  # Owned container removal below terminates the test process.
        for kind, name in reversed(owned):
            fmt = "{{index .Config.Labels \"mapsservice.release.composition.run\"}}" if kind == "container" else "{{index .Labels \"mapsservice.release.composition.run\"}}"
            owner, code = call("owner-" + name, ["docker", kind, "inspect", "--format", fmt, name], required=False)
            if code or owner.strip() != stamp:
                report["errors"].append("owned cleanup mismatch " + name)
                continue
            if kind == "container":
                call("logs-" + name, ["docker", "logs", "--tail", "60", name], required=False)
                call("resources-" + name, ["docker", "inspect", "--format", "{{json .HostConfig}}", name], required=False)
            _, code = call("cleanup-" + name, ["docker", kind, "rm", *( ["--force"] if kind == "container" else []), name], required=False)
            if code:
                report["errors"].append("owned cleanup failed " + name)
        if workspace_child is not None:
            try:
                workspace_child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                report['errors'].append('owned docker exec did not exit after container cleanup')
            report['commands'].append(dict(name='native-workspace-exit', exit_code=workspace_child.poll()))
        if workspace_log is not None:
            workspace_log.close()
        for name, digest in report["inputs_sha256"].items():
            path = ROOT / name
            if not path.is_file() or sha(path) != digest:
                report["errors"].append("input drift " + name)
        if report["errors"]:
            report["status"] = "failed"
        report["finished_at_utc"] = now()
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        report["artifacts_sha256"] = {str(path.relative_to(out)): sha(path) for path in out.rglob("*") if path.is_file()}
        (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "evidence": str((out / "report.json").relative_to(ROOT)), "elapsed_seconds": report.get("elapsed_seconds"), "errors": report["errors"]}, indent=2), flush=True)
    return report["status"] != "passed"


if __name__ == "__main__":
    raise SystemExit(main())
