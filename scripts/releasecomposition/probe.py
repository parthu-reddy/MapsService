#!/usr/bin/env python3
"""One bounded native graph/tile/search release-pool composition proof."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
import secrets
import shutil
import subprocess
import socket
import sys
import time
import threading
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


def directions_graph(stamp):
    """The sealed synthetic graph and corpus of a directions run on today's engine, in the profile report's shape. A run that
    stopped later, in its browser part, still counts: its graph, corpus and native cases were done before that."""
    doc = json.loads((ROOT / 'evidence/P09/directions-runs' / stamp / 'report.json').read_text())
    needed = {'NativeAlternativesAndPathNarratives', 'OrderedRepeatedStopsAndEveryValidatedMode', 'DistinctFailuresAndShortRoutes', 'NativeTimeoutEngineStopAndRecovery'}
    if not doc.get('profile_corpus_cases') or not needed <= set(doc.get('cases_passed', [])):
        raise ValueError('directions run has no proven graph ' + stamp)
    return {'engine_image': doc['engine_image'], 'candidate_files_sha256': doc['candidate_files_sha256'],
            'runtime_directory': '.tools/P09/directions/' + stamp}


def taken_away(before, after, commands):
    """Containers that were here before and are gone, as (by this run, by others). Other work on the same machine ends its
    own containers at any time, so only one that this run's commands name is this run's doing."""
    missing = {ident: name for ident, name in before.items() if ident not in after}
    named = {word for command in commands if command.get('argv', [])[:1] == ['docker'] for word in command['argv'][1:]}
    mine = sorted(name for ident, name in missing.items() if {ident, ident[:12], name} & named)
    return mine, sorted(set(missing.values()) - set(mine))


def retire_managed_executables(report, runtime):
    """Only verified successful owned builds; validate all identities first."""
    if report.get('status') != 'passed' or report.get('errors'):
        return
    started = time.monotonic()
    removed = []
    cause = 'none'
    try:
        targets = [(runtime / 'composition.test', report['binary_sha256'])]
        for name,key in [('maps-release','product_binary_sha256'),('maps-graph','graph_supervisor_binary_sha256'),('maps-jobs','import_worker_binary_sha256')]:
            if key in report:targets.append((runtime/name,report[key]))
        for name,digest in report.get('skew_build_binary_sha256',{}).items():
            if name not in ['index-host','index']:raise ValueError('unexpected_skew_build_role')
            targets.append((runtime/name,digest))
        for target, digest in targets:
            info = target.lstat()
            if target.is_symlink() or not target.is_file() or info.st_nlink != 1 or sha(target) != digest:
                raise ValueError('owned_build_identity_changed')
        for target, digest in targets:
            target.unlink()
            removed.append(dict(path=str(target), sha256=digest))
    except Exception:
        cause = 'scratch_identity_or_removal_refused'
        report['errors'].append(cause)
        report['status'] = 'failed'
    report['successful_scratch_cleanup'] = dict(operation='release_fixture_cleanup', stage='verified_executables',
        run_id=report['run_id'], duration_seconds=time.monotonic()-started, error_kind=cause, removed=removed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--failed-import', action='store_true', help='same immutable malformed candidate: actual ENOSPC, native SQL rollback, bounded retry and SIGTERM during normal public postal/MVT reads; requires --startup')
    parser.add_argument('--rated-build-isolation', type=Path, help='distinct30minute public-load isolation acceptance policy; requires --startup --build-isolation')
    parser.add_argument('--build-isolation', action='store_true', help='measure actual connected candidate exhaustion alongside compiled public host reads; requires --startup')
    parser.add_argument('--reuse-skew-inputs',type=Path,help='reuse exact sealed S1/S2 and acquired bytes from a retained skew application failure')
    parser.add_argument('--search-skew',action='store_true',help='two real separately owned search indexes; explicit allowed skew, changed/deleted details and rendered endpoint selection; requires --workspace')
    parser.add_argument('--managed-startup', action='store_true', help='select same-Linux managed host with full native providers, late abort/cancel and restart; no browser replay')
    parser.add_argument('--recovery-only',action='store_true',help='omit the separately verified retention clock/fence drill; require --object-rollback and an exact current compiled host from retained startup report')
    parser.add_argument('--search-recovery',action='store_true',help='candidate import kill/retry and actual scratch ENOSPC while last-good search serves; requires --startup')
    parser.add_argument('--object-rollback',action='store_true',help='actual owned PMTiles corruption, refusal and compatible prior native rollback; requires --startup')
    parser.add_argument('--outages', action='store_true', help='actual owned graph/search stop and recovery with rendered independent map/PIN checks; requires --startup')
    parser.add_argument('--workspace', action='store_true')
    parser.add_argument('--startup', action='store_true', help='exercise normal maps-release startup and runtime browser discovery')
    parser.add_argument('--analyses', action='store_true', help='include separately supervised release-pinned analysis workers and prior/current product overlap')
    parser.add_argument('--schema-candidate-report', type=Path, help='reuse exact compiled incompatible candidate from the owned schema downgrade proof')
    parser.add_argument('--base', choices=['/', '/maps-service/'], default='/')
    parser.add_argument('--project', action='append', choices=['chromium-desktop', 'firefox-desktop'])
    parser.add_argument('--stand-in', action='append', default=[], metavar='martin=IMAGE', help='run this image, already here, on the retained fixture bytes when the image that made them is gone; the report names it')
    parser.add_argument('--directions-run', metavar='STAMP', help="use the sealed graph of this directions run instead of the retained profile run's, whose engine is no longer the pinned one")
    args = parser.parse_args()
    if args.failed_import and (not args.startup or args.build_isolation or args.analyses or args.managed_startup or args.outages or args.search_skew or args.object_rollback or args.search_recovery or args.schema_candidate_report):
        parser.error('--failed-import requires ordinary --startup alone')
    if args.rated_build_isolation and not args.build_isolation:
        parser.error('--rated-build-isolation requires --build-isolation')
    if args.build_isolation and (not args.startup or args.analyses or args.managed_startup or args.outages or args.search_skew or args.object_rollback or args.search_recovery or args.schema_candidate_report):
        parser.error('--build-isolation requires ordinary --startup alone')
    if args.reuse_skew_inputs and not args.search_skew:parser.error('--reuse-skew-inputs requires --search-skew')
    if args.search_skew and (not args.workspace or args.startup or args.managed_startup or args.analyses):parser.error('--search-skew requires ordinary --workspace')
    if args.recovery_only and (not args.object_rollback or not args.startup):
        parser.error('--recovery-only requires --startup --object-rollback')
    if args.search_recovery and (not args.startup or args.analyses or args.managed_startup or args.schema_candidate_report):
        parser.error('--search-recovery requires ordinary --startup')
    if args.object_rollback and (not args.startup or args.analyses or args.managed_startup or args.schema_candidate_report):
        parser.error('--object-rollback requires ordinary --startup')
    if args.outages and (not args.startup or args.analyses or args.managed_startup or args.schema_candidate_report):
        parser.error('--outages requires ordinary --startup')
    if args.schema_candidate_report and (not args.startup or args.analyses or args.managed_startup):
        parser.error('--schema-candidate-report requires ordinary --startup without analysis/managed variants')
    if args.managed_startup and (args.workspace or args.startup or args.analyses or args.project or args.base != '/'):
        parser.error('--managed-startup is a distinct native root selection')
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
    go = ROOT / ".tools/go/go1.27.5-darwin-arm64/go/bin/go"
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
    if args.directions_run:
        profile, profile_report = directions_graph(args.directions_run), ROOT / 'evidence/P09/directions-runs' / args.directions_run / 'report.json'
    else:
        profile, profile_report = require_report(PROFILE_REPORT), PROFILE_REPORT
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
    prefix = "maps-release-composition-" + secrets.token_hex(5)
    label = "mapsservice.release.composition.run=" + stamp
    owned = []
    workspace_child = None
    workspace_log = None
    outage_controller = None
    skew_peer = None
    skew_log = None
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
        # A clone may explicitly reuse the pinned Go binary through .tools.
        # Every other source retains the existing resolved-workspace check.
        resolved = path.resolve()
        if path == go:
            relative = str(go.relative_to(ROOT))
        else:
            relative = str(resolved.relative_to(ROOT))
        digest = sha(resolved)
        if relative in report["inputs_sha256"] and report["inputs_sha256"][relative] != digest:
            raise ValueError("input drift while observing " + relative)
        report["inputs_sha256"][relative] = digest
        snapshot = out / "sources" / (relative + ".snapshot")
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        if not snapshot.exists():
            shutil.copyfile(resolved, snapshot)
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
        for item in [Path(__file__), ROOT / "scripts/dev/owned_process.py", ROOT / "scripts/implementation/fixture_diagnostics.py", go, ROOT / "go.mod", ROOT / "go.sum", ROOT / "AGENTS.md", ROOT / "docs/testing/AUTOMATION.md", ROOT / "scripts/searchindex/native.sh", ROOT / "scripts/discovery/native.py", ROOT / "scripts/releasecomposition/outages.py", ROOT / "scripts/testing/browser_inventory.py", ROOT / "scripts/releasecomposition/search_recovery.py"]:
            observe(item)
        if args.build_isolation:
            observe(ROOT/'scripts/releasecomposition/build_isolation.py')
        if args.failed_import:
            observe(ROOT/'scripts/releasecomposition/failed_import.py'); observe(ROOT/'tools/source_intake.py')
            from failed_import import prepare
            prepare(runtime/'import-fixtures')
            for item in (runtime/'import-fixtures').rglob('*'):
                if item.is_file(): observe(item)
            sys.path.insert(0,str(ROOT/'scripts/testing'))
            from go_closure import project_inputs
            for item in project_inputs(ROOT,str(go),native_env,['./cmd/maps-jobs'],report): observe(item)
        if args.rated_build_isolation:
            observe(args.rated_build_isolation); observe(ROOT/'config/operator/production-workload.v1.json')
        if args.search_skew:
            observe(ROOT/'scripts/releasecomposition/skew_inputs.py');observe(ROOT/'tests/fixtures/basemap/region.osm')
        if args.schema_candidate_report:
            candidate_report = args.schema_candidate_report.resolve()
            candidate_doc = json.loads(candidate_report.read_text())
            if candidate_doc.get('errors') or candidate_doc.get('outcome') != 'passed_database_upgrade_rehearsal' or not candidate_doc.get('schema_downgrade_restart_passed'):
                raise ValueError('candidate schema proof is not complete')
            candidate_runtime = ROOT / candidate_doc['runtime_directory']
            # Test bodies and runner orchestration changed for this additional
            # native proof. Every actual baseline/candidate production source,
            # embed and module input remains exact; do not call this a fresh build.
            for name, digest in candidate_doc['inputs_sha256'].items():
                if name in ['go.mod','go.sum'] or name.startswith(('internal/','cmd/')) and not name.endswith('_test.go'):
                    if sha(ROOT/name)!=digest:raise ValueError('candidate application production source drift '+name)
                    observe(ROOT/name)
            for name,digest in candidate_doc['candidate_recipe']['source_sha256'].items():
                if name in ['go.mod','go.sum'] or name.startswith(('internal/','cmd/')) and not name.endswith('_test.go'):
                    snapshot=candidate_report.parent/'candidate-source'/(name+'.snapshot')
                    if sha(snapshot)!=digest:raise ValueError('candidate derived source drift')
                    observe(snapshot)
            candidate_product=candidate_runtime/'candidate-maps-release'
            candidate_cli=candidate_runtime/'candidate-maps-db'
            for path in [candidate_product,candidate_cli]:
                if sha(path)!=candidate_doc['candidate_binaries_sha256'][path.name]:raise ValueError('candidate executable drift')
                observe(path)
            observe(candidate_report)
            (out/'schema-proof').mkdir(mode=0o777)
            (out/'schema-proof').chmod(0o777)
            report['schema_candidate_reuse']={'report':str(candidate_report.relative_to(ROOT)),'binary_sha256':{p.name:sha(p) for p in [candidate_product,candidate_cli]},'production_sources_exact':True,'scope':'Exact production source/module/embed and derived candidate source/executable bytes reused; changed test/runner sources are freshly executed by this native composition.'}
        packages = ['./internal/releasepool'] + (['./cmd/maps-release', './cmd/maps-graph'] if args.managed_startup else [])
        raw, _ = call("dependency-closure", [go, "list", "-tags", "integration", "-deps", "-test", "-json", *packages])
        decoder = json.JSONDecoder()
        while raw.strip():
            doc, end = decoder.raw_decode(raw.lstrip())
            raw = raw.lstrip()[end:]
            directory = Path(doc.get("Dir", "/"))
            if directory.is_relative_to(ROOT) and doc.get("Module", {}).get("Main"):
                for name in doc.get("GoFiles", []) + doc.get("TestGoFiles", []) + doc.get("EmbedFiles", []):
                    path = directory / name
                    if path.resolve().is_relative_to(ROOT) and path.is_file():
                        observe(path)
        for folder in ["internal/releasepool", "internal/releasegraph", "internal/releasetiles", "internal/releasesearch", "internal/releases", "internal/routing", "internal/routinggraph", "internal/discovery", "internal/searchindex", "internal/ingestion", "internal/publicmaps", "internal/mapassets", "internal/platform/database"]:
            for path in (ROOT / folder).rglob("*.go"):
                observe(path)

        if args.managed_startup:
            report['scope'] = 'Compiled maps-release owns two independently runtime-pinned foreground Valhalla children in one Linux host. Actual durable synthetic DB, Martin/assets, restored Nominatim and postal warm before late web abort, signal cancellation, durable switch, prior/current set reads and restart/concurrent drain. Explicit owned socket volume and search network namespace preserve fixed search protocols; other providers remain external. No browser, full reference/collector, source/India or production acceptance.'
            report['selection'].update(managed_startup=True, managed_engines=2, browser_executions=0)

        if args.workspace:
            report['scope'] = 'Opt-in React workspace rendering actual tiny Martin MVT/glyph/sprite/assets, live restored Nominatim/PostGIS search and Valhalla/profile-certified directions through one release-pool pin. Synthetic complete manifest/source fixture; no source admission, cross-source compatibility, default activation, postal/private/identity, India/distributed/operator/device/production or whole-unit acceptance.'
            report['selection'].update(browser_executions=len(projects), projects=projects, base=args.base)
            if args.search_skew:
                report['scope'] = 'Owned synthetic release registry, Martin basemap and two Nominatim/PostGIS search and POI snapshots. Chromium observes allowed and over-limit skew, last-good serving, separate source dates and moved/deleted selection. Production source rights, deployment, private identity, India coverage and whole-unit acceptance remain open.'
                report['selection']['native'] = 'Durable fixture publication and over-limit refusal with last-good map, search and POI serving'
            for folder in ['apps/web/src', 'tests/e2e/releasepool']:
                for path in (ROOT / folder).rglob('*'):
                    if path.is_file():
                        observe(path)
            for name in ['apps/web/package.json', 'apps/web/package-lock.json', 'apps/web/vite.config.ts', 'apps/web/tsconfig.json', 'apps/web/index.html', 'scripts/dev/maplibre-assets.mjs', 'tests/e2e/package.json', 'tests/e2e/package-lock.json', 'tests/e2e/playwright.config.ts', 'tests/e2e/release-workspace-live.config.ts']:
                observe(ROOT / name)
            for name, argv, expected in [('go-version', [go, 'version'], 'go1.27.5'), ('node-version', ['node', '--version'], 'v24.16.0'), ('npm-version', ['npm', '--version'], '11.13.0')]:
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
        graph_host = profile_runtime / 'maps-graph'
        if args.managed_startup or args.directions_run or not graph_host.is_file():
            # Old successful disposable executables may already be retired.
            # Recompile only the supervisor against current pinned source; the
            # verified retained native graph/corpus bytes are never rebuilt.
            for source in (ROOT / 'cmd/maps-graph').glob('*.go'):
                observe(source)
            graph_host = runtime / 'maps-graph'
            call('build-graph-supervisor', [go, 'build', '-o', graph_host, './cmd/maps-graph'], timeout=105, custom=native_env)
            report['graph_supervisor_binary_sha256'] = sha(graph_host)
        elif sha(graph_host) != profile['binary_sha256']['maps-graph']:
            raise ValueError('retained graph host binary drift')
        checked_files(TILE_REPORT.parent, tiles["artifacts_sha256"], ["fixtures/snapshot/manifest.json", "fixtures/snapshot/schema.json", "fixtures/snapshot/basemap.mbtiles", "fixtures/snapshot/basemap.pmtiles", "fixtures/assets/manifest.json", "fixtures/assets/schema.json", "fixtures/assets/styles/streets.json"])
        checked_files(search_runtime, search["fixtures_sha256"], ["candidate/manifest.json", "candidate/index.dump", "candidate/source.osm", "acquired/source-manifest.json", "acquired/osm-config.json"])
        for source in [profile_report, TILE_REPORT, SEARCH_REPORT]:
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
        if args.startup or args.managed_startup:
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

        if args.failed_import:
            call('build-import-worker', [go,'build','-o',runtime/'maps-jobs','./cmd/maps-jobs'], custom=native_env)
            report['import_worker_binary_sha256']=sha(runtime/'maps-jobs')

        if args.search_skew:
            sys.path.insert(0,str(ROOT/'scripts/releasecomposition'))
            from skew_inputs import prepare
            if args.reuse_skew_inputs:
                previous=args.reuse_skew_inputs.resolve();prior=json.loads(previous.read_text());observed=prior['inputs_sha256'];skew_paths={};source_hashes=prior['search_skew_inputs']['source_hashes']
                # Exact full candidate/acquisition closure, no reseal or mutated
                # native DB reuse. Each current serving namespace restores fresh.
                for name in ['s1','s2']:
                    original_root=ROOT/'.tools/P13/release-composition'/prior['run_id']/name
                    target=runtime/name
                    selected={n:h for n,h in observed.items() if (ROOT/n).is_relative_to(original_root)}
                    actual={str(p.relative_to(ROOT)) for p in original_root.rglob('*') if p.is_file()}
                    if not selected or actual!=set(selected):raise ValueError('skew_reuse_file_inventory_mismatch')
                    for n,h in selected.items():
                        p=ROOT/n
                        if p.is_symlink() or sha(p)!=h:raise ValueError('skew_reuse_hash_mismatch')
                        observe(p)
                    shutil.copytree(original_root,target)
                    skew_paths[name]=target
                if source_hashes['s2']!=sha(ROOT/'tests/fixtures/basemap/region.osm'):raise ValueError('skew_reuse_T2_source_mismatch')
                observe(previous)
                report['skew_input_reuse']=dict(report=str(previous.relative_to(ROOT)),scope='Exact sealed S1/S2/acquisition bytes only; native DB/read models/adapters/browser rebuilt fresh.')
            else:
                skew_paths,source_hashes=prepare(ROOT,runtime,out,call,go,native_env,owned,label,stamp)
                report['skew_build_binary_sha256']={name:sha(runtime/name) for name in ['index-host','index']}
            archive_doc=require_report(ROOT/'evidence/P06/archive-runs/20261020T044240.680458Z/build-a/report.json')
            if archive_doc['bundle_inputs_sha256']['source.osm']!=source_hashes['s2']:raise ValueError('T2_actual_source_lineage_mismatch')
            search_runtime=skew_paths['s1']
            review=out/'skew-review.json';review.write_text(json.dumps(dict(scope='Self-authored local permitted S1search/T2tiles skew only',s1_source_sha256=source_hashes['s1'],s2_source_sha256=source_hashes['s2'],map_source_time='2026-10-26T00:00:00Z',s1_source_time='2026-10-25T00:00:00Z',max_skew_seconds=86400,changed=dict(id='osm:node:2',old_name='Earlier Synthetic Cafe',old_point=[77.597,12.975],new_name='Synthetic Cafe',new_point=[77.5965,12.9745]),deleted=dict(id='osm:node:9102',old_point=[77.598,12.976],present_in_s2=False),tile_archive_sha256=tiles['artifacts_sha256']['fixtures/snapshot/basemap.pmtiles'],archive_source_report='evidence/P06/archive-runs/20261020T044240.680458Z/build-a/report.json',policy='Keep retained S1 result/detail/endpoint geometry on original pin; current S2 changed/deleted identity cannot silently replace it',source_admitted=False),indent=2)+'\n')
            observe(review)
            report['search_skew_inputs']=dict(source_hashes=source_hashes,review=str(review.relative_to(ROOT)))
            for root in skew_paths.values():
                for p in root.rglob('*'):
                    if p.is_file():observe(p)

        endpoint, _ = call("local-docker", ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"])
        if not endpoint.strip().startswith("unix://") or os.environ.get("DOCKER_HOST") or os.environ.get("DOCKER_CONTEXT"):
            raise ValueError("local Unix Docker context required")
        if args.rated_build_isolation:
            cpu_policy=json.loads(args.rated_build_isolation.read_text())
            if cpu_policy.get('cpu_placement')!={'serving':'0,1,2,3','graph_and_tiles':'4','candidate':'5','generator':'6'} or cpu_policy.get('minimum_fixture_host_cpus')!=7:raise ValueError('rated_cpu_placement_mismatch')
            available,_=call('rated-host-cpus',['docker','info','--format','{{.NCPU}}'])
            if int(available)<7:raise ValueError('rated_cpu_placement_unavailable')
            report['cpu_placement']=dict(host_available_cpus=int(available),fixture=cpu_policy['cpu_placement'],total_fixture_core_ids=[0,1,2,3,4,5,6],scope='Ownedfixtureplacementonly;nohostconfigurationchange orproductionrating.')
        preexisting, _ = call('preexisting-containers', ['docker', 'ps', '--all', '--no-trunc', '--format', '{{.ID}} {{.Names}}'])
        report['preexisting_containers'] = dict(line.split() for line in preexisting.splitlines())
        network = prefix + "-net"
        call("network", ["docker", "network", "create", "--internal", "--label", label, network])
        owned.append(("network", network))
        graph_name, martin_name, search_name = prefix + "-graph", prefix + "-martin", prefix + "-search"
        graph_image, martin_image, search_image = profile["engine_image"], tiles["martin_image"], search["engine_image"]
        # The page refuses a release whose file list is not today's, so the bundle comes from today's builder. The retained
        # tiles stay: they must have been made for the same tile schema.
        map_assets = runtime / 'map-assets'
        spec = importlib.util.spec_from_file_location('composition_map_assets', ROOT / 'scripts/mapassets/build.py')
        bundle = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bundle)
        bundle.build(map_assets)
        if sha(map_assets / 'schema.json') != sha(tile_fixture / 'snapshot/schema.json'):
            raise ValueError('retained tiles were made for another tile schema')
        report['map_assets_manifest_sha256'] = sha(map_assets / 'manifest.json')
        chosen = dict(value.split('=', 1) for value in args.stand_in)
        if set(chosen) - {'martin'}:
            raise ValueError('unknown stand-in')
        martin_image = chosen.get('martin', martin_image)
        # Some helpers start a container without --pull never, which would fetch a missing image by itself.
        for name, image in (('graph', graph_image), ('martin', martin_image), ('search', search_image)):
            call('image-here-' + name, ['docker', 'image', 'inspect', '--format', '{{.Id}}', image])
        report['images'] = {'graph': graph_image, 'martin': martin_image, 'search': search_image, 'stand_ins': chosen}
        local_graph_volume = None
        if args.rated_build_isolation:
            graph_source = profile_runtime / 'g4'
            copied = {}
            total_bytes = 0
            for source in sorted(graph_source.rglob('*')):
                if source.is_symlink():raise ValueError('graph_copy_symlink_refused')
                if source.is_file():
                    relative=str(source.relative_to(graph_source))
                    if any(c.isspace() for c in relative) or relative.startswith('-'):raise ValueError('graph_copy_unsafe_path')
                    copied[relative]=sha(source);total_bytes+=source.stat().st_size
            if not copied or len(copied)>256 or total_bytes>16<<20:raise ValueError('bounded_graph_copy_resource_gate')
            expected=out/'linux-graph-copy.sha256'
            expected.write_text(''.join(digest+'  '+name+'\n' for name,digest in copied.items()))
            local_graph_volume=prefix+'-graph-data'
            call('linux-graph-volume',['docker','volume','create','--label',label,local_graph_volume]);owned.append(('volume',local_graph_volume))
            seed=prefix+'-graph-seed'
            call('create-linux-graph-seed',['docker','create','--name',seed,'--label',label,'--platform','linux/arm64','--pull','never','--user','0:0','--network','none','--read-only','--memory','128m','--memory-swap','128m','--cpus','1','--pids-limit','32','--cap-drop','ALL','--security-opt','no-new-privileges:true','--mount','type=bind,src='+str(graph_source)+',dst=/source,readonly','--mount','type=bind,src='+str(expected)+',dst=/expected.sha256,readonly','--mount','type=volume,src='+local_graph_volume+',dst=/data','--entrypoint','/bin/sh',graph_image,'-c','cp -a /source/. /data/ && find /data -type d -exec chmod 0555 {} + && find /data -type f -exec chmod 0444 {} + && cd /data && sha256sum -c /expected.sha256'])
            owned.append(('container',seed))
            raw,_=call('seed-linux-graph',['docker','start','--attach',seed],timeout=30)
            if raw.splitlines()!=[name+': OK' for name in copied]:raise ValueError('linux_graph_copy_hash_inventory_mismatch')
            call('remove-linux-graph-seed',['docker','container','rm',seed]);owned.remove(('container',seed))
            report['native_graph_storage']=dict(kind='owned_linux_volume_readonly_consumers',volume=local_graph_volume,source=str(graph_source.relative_to(ROOT)),files_sha256=copied,total_bytes=total_bytes,full_live_verification_unchanged=True,source_admitted=False)
        graph_args = ["docker", "run", "--detach", "--name", graph_name, "--label", label, "--network", network, "--platform", "linux/arm64", "--pull", "never", "--read-only", "--memory", "512m", "--memory-swap", "512m", "--cpus", "1", "--pids-limit", "128", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--tmpfs", "/tmp:rw,size=32m", "--mount", "type=bind,src=" + str(profile_runtime / "g4") + ",dst=/data,readonly", "--mount", "type=bind,src=" + str(graph_host) + ",dst=/maps-graph,readonly", graph_image, "/maps-graph", "serve", "--root", "/data", "--listen", "0.0.0.0:8792"]
        if args.rated_build_isolation:
            graph_args[2:2]=['--cpuset-cpus','4']
            graph_args[graph_args.index('type=bind,src='+str(profile_runtime/'g4')+',dst=/data,readonly')]='type=volume,src='+local_graph_volume+',dst=/data,readonly'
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
        if args.rated_build_isolation:martin_args[2:2]=['--cpuset-cpus','4']
        call("start-martin", martin_args)
        owned.append(("container", martin_name))
        waiter = "import sys,time,urllib.request\nfor _ in range(80):\n try:\n  urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=2).read();urllib.request.urlopen('http://'+sys.argv[2]+':3000/catalog',timeout=2).read();break\n except OSError: time.sleep(.25)\nelse: raise RuntimeError('graph or martin unavailable')"
        call("wait-graph-martin", ["docker", "run", "--rm", "--network", network, "--platform", "linux/arm64", "--memory", "128m", graph_image, "python3", "-c", waiter, graph_name, martin_name], timeout=30)

        recipe = (ROOT / "scripts/searchindex/native.sh").read_text()
        original = "exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1"
        if recipe.count(original) != 1:
            raise ValueError("unreviewed native search recipe")
        native_script = runtime / "native.sh"
        native_command = "exec runuser -u nominatim -- python3 /native.py"
        if args.outages:
            # Keep the owned SQL/database namespace alive when the actual native
            # HTTP child is terminated; the controller restarts only that child.
            native_command = "runuser -u nominatim -- python3 /native.py &\napi_pid=$!\nwait \"$api_pid\" || true\nexec sleep infinity"
        native_script.write_text(recipe.replace(original, native_command))
        search_args = ["docker", "run", "--detach", "--name", search_name, "--label", label, "--network", network, "--platform", "linux/arm64", "--pull", "never", "--memory", "2g", "--memory-swap", "2g", "--cpus", "1", "--pids-limit", "256", "--shm-size", "128m", "--security-opt", "no-new-privileges", "--env", "MAPS_SEARCH_FIXTURE=owned-disposable", "--env", "MAPS_DISCOVERY_FIXTURE=owned-disposable", "--env", "MAPS_RELEASE_SEARCH_FIXTURE=owned-disposable", "--env", "MAPS_RELEASE_COMPOSITION_FIXTURE=owned-disposable", "--env", "MAPS_RELEASE_COMPOSITION_GRAPH=http://" + graph_name + ":8002", "--env", "MAPS_RELEASE_COMPOSITION_MARTIN=http://" + martin_name + ":3000", "--mount", "type=bind,src=" + str(search_runtime / "candidate") + ",dst=/candidate,readonly", "--mount", "type=bind,src=" + str(search_runtime / "acquired") + ",dst=/acquired,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "g4") + ",dst=/graphs/g4,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "corpus.json") + ",dst=/graphs/corpus.json,readonly", "--mount", "type=bind,src=" + str(profile_runtime / "coverage") + ",dst=/coverage,readonly", "--mount", "type=bind,src=" + str(tile_fixture / "snapshot") + ",dst=/tiles/snapshot,readonly", "--mount", "type=bind,src=" + str(map_assets) + ",dst=/tiles/assets,readonly", "--mount", "type=bind,src=" + str(binary) + ",dst=/composition.test,readonly", "--mount", "type=bind,src=" + str(native_script) + ",dst=/native.sh,readonly", "--mount", "type=bind,src=" + str(ROOT / "scripts/discovery/native.py") + ",dst=/native.py,readonly", "--entrypoint", "/bin/bash", search_image, "/native.sh", "restore"]
        search_args[2:2]=['--env','MAPS_RELEASE_COMPOSITION_RUN='+stamp]
        if args.failed_import:
            search_args[2:2]=['--tmpfs','/scratch-full:rw,size=16m','--mount','type=bind,src='+str(runtime/'maps-jobs')+',dst=/maps-jobs,readonly','--mount','type=bind,src='+str(runtime/'import-fixtures')+',dst=/import-fixtures,readonly']
        if args.rated_build_isolation:
            search_args[2:2]=['--env','MAPS_BUILD_ISOLATION_RATED=owned-disposable','--cpuset-cpus','0,1,2,3']
            search_args[search_args.index('type=bind,src='+str(profile_runtime/'g4')+',dst=/graphs/g4,readonly')]='type=volume,src='+local_graph_volume+',dst=/graphs/g4,readonly'
            # Separate explicit serving budget for the sustained load selection.
            load_policy=json.loads(args.rated_build_isolation.read_text())
            if load_policy.get('serving_application_database_cpus')!=4:raise ValueError('serving_load_budget_mismatch')
            search_args[search_args.index('--cpus')+1]='4'
            report['serving_load_budget']=dict(application_database_cpus=4,graph_cpus=1,builder_cpus=1,db_connections=8,scope='Measured development isolation envelope; no complete-stack production rating.')
        if args.workspace:
            ingress = prefix + '-ingress'
            call('workspace-ingress-network', ['docker', 'network', 'create', '--label', label, ingress])
            owned.append(('network', ingress))
            search_args[search_args.index('--network') + 1] = ingress
            search_args[2:2] = ['--publish', '127.0.0.1:' + str(browser_port) + ':8781', '--env', 'MAPS_RELEASE_WORKSPACE=owned-disposable', '--env', 'MAPS_RELEASE_WORKSPACE_ORIGIN=' + origin, '--env', 'MAPS_POOL_BASE=' + args.base, '--env', 'MAPS_RELEASE_WORKSPACE_ASSETS=/workspace-assets', '--mount', 'type=bind,src=' + str(assets) + ',dst=/workspace-assets,readonly']
            if args.search_recovery or args.build_isolation or args.failed_import:
                search_args[2:2]=['--env','MAPS_SEARCH_RECOVERY=owned-disposable']
            if args.recovery_only:
                current=json.loads((ROOT/'evidence/P13/release-composition-runs/20261030T051136.828052Z/report.json').read_text())
                if current['status']!='passed' or sha(product)!=current['product_binary_sha256']:
                    raise ValueError('exact_current_host_retention_reuse_failed')
                report['retention_reuse']=dict(report='evidence/P13/release-composition-runs/20261030T051136.828052Z/report.json',product_binary_sha256=sha(product),reason='unchanged compiled product/native archive inputs; prior complete retention drill passed, current distinct object/outage/search recovery executes fresh')
                search_args[2:2]=['--env','MAPS_RECOVERY_ONLY=owned-disposable']
            if args.object_rollback:
                (out/'object-proof').mkdir(mode=0o777)
                search_args[2:2]=['--env','MAPS_OBJECT_ROLLBACK=owned-disposable','--mount','type=bind,src='+str(out/'object-proof')+',dst=/object-proof']
            if args.startup:
                offset = search_args.index('MAPS_POOL_BASE='+args.base)
                search_args[offset] = 'MAPS_POOL_BASE='+args.base+'api/v1/release/'
                search_args[2:2] = ['--env', 'MAPS_RELEASE_STARTUP=owned-disposable', '--env', 'MAPS_POOL_UI_BASE='+args.base, '--mount', 'type=bind,src='+str(product)+',dst=/maps-release,readonly']
                if args.schema_candidate_report:
                    search_args[2:2] = ['--env','MAPS_SCHEMA_CANDIDATE=owned-disposable','--mount','type=bind,src='+str(candidate_product)+',dst=/maps-release-candidate,readonly','--mount','type=bind,src='+str(candidate_cli)+',dst=/maps-db-candidate,readonly','--mount','type=bind,src='+str(out/'schema-proof')+',dst=/schema-proof']
                if args.analyses:
                    search_args[2:2] = ['--env', 'MAPS_RELEASE_ANALYSIS_PREFIX='+prefix, '--mount', 'type=bind,src='+str(prior_product)+',dst=/maps-release-prior,readonly', '--mount','type=bind,src='+str(prior_assets)+',dst=/prior-workspace-assets,readonly']
        if args.managed_startup:
            socket_volume = prefix + '-socket'
            call('socket-volume', ['docker', 'volume', 'create', '--label', label, socket_volume])
            owned.insert(1, ('volume', socket_volume))
            search_args[2:2] = ['--mount', 'type=volume,src=' + socket_volume + ',dst=/var/run/postgresql']
        if args.search_skew:
            results=out/'results';results.mkdir(mode=0o777);results.chmod(0o777)
            search_args[2:2]=['--mount','type=bind,src='+str(results)+',dst=/results']
            search_args[2:2]=['--env','MAPS_SEARCH_SKEW=owned-disposable','--env','MAPS_SKEW_PEER=http://'+prefix+'-skew-peer:8782','--mount','type=bind,src='+str(review)+',dst=/skew-review.json,readonly','--mount','type=bind,src='+str(ROOT/'tests/fixtures/basemap/region.osm')+',dst=/skew-map-source.osm,readonly']
            peer_args=list(search_args)
            peer_args[peer_args.index('--name')+1]=prefix+'-skew-peer'
            # Peer is internal only, has its own PostgreSQL/loopback native
            # namespace and candidate root. No second published browser port.
            if '--publish' in peer_args:
                at=peer_args.index('--publish');del peer_args[at:at+2]
            for at,value in enumerate(peer_args):
                if isinstance(value,str):peer_args[at]=value.replace(str(skew_paths['s1']),str(skew_paths['s2']))
            call('start-skew-peer',peer_args,timeout=45);owned.append(('container',prefix+'-skew-peer'))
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
        call("probe-graph-engine-from-search", ["docker", "exec", "--user", "nominatim", search_name, "python3", "-c", "import os,json,urllib.request;u=os.environ['MAPS_RELEASE_COMPOSITION_GRAPH']+'/status';r=urllib.request.urlopen(urllib.request.Request(u,data=b'{\\\"verbose\\\":true}',headers={'Content-Type':'application/json'}),timeout=3);v=json.load(r);assert r.status==200 and v.get('version')=='3.9.3' and v.get('has_tiles') is True"], timeout=10)
        if args.search_skew:
            peer_name=prefix+'-skew-peer'
            call('wait-skew-peer-native',['docker','exec',peer_name,'python3','-c',search_wait],timeout=65)
            call('skew-peer-local-auth',['docker','exec',peer_name,'python3','-c',"from pathlib import Path;Path('/etc/postgresql/16/main/pg_hba.conf').write_text('local all all trust\\n')"])
            call('skew-peer-reload-auth',['docker','exec',peer_name,'pg_ctlcluster','16','main','reload'])
            call('skew-peer-app-db',['docker','exec','--user','nominatim',peer_name,'createdb','maps'])
            skew_log=(out/'skew-peer.stdout').open('w')
            skew_peer=subprocess.Popen(['docker','exec','--user','nominatim',peer_name,'/composition.test','-test.v','-test.run','^TestNativeSearchSkewPeer$','-test.timeout','5m'],cwd=ROOT,env=env,text=True,stdout=skew_log,stderr=subprocess.STDOUT)
            wait="import urllib.request,time\nfor _ in range(120):\n try: urllib.request.urlopen('http://127.0.0.1:8782/binding',timeout=2).read();break\n except OSError:time.sleep(.25)\nelse:raise RuntimeError('owned_successor_adapter_not_ready')"
            call('wait-skew-peer',['docker','exec',peer_name,'python3','-c',wait],timeout=40)
        native_container, native_user = search_name, 'nominatim'
        if args.managed_startup:
            # Only the disposable fixture role is added. Product maps DB still
            # uses www-data; root's native probe inherits its existing read grants.
            call('owned-search-reader-role', ['docker', 'exec', '--user', 'nominatim', search_name, 'psql', '-v', 'ON_ERROR_STOP=1', 'nominatim', '-c', 'CREATE ROLE root LOGIN IN ROLE "www-data"'])
            host_name = prefix + '-managed-host'
            mounts = [(search_runtime / 'candidate', '/candidate'), (search_runtime / 'acquired', '/acquired'), (profile_runtime / 'g4', '/graphs/g4'), (profile_runtime / 'g4', '/data'), (profile_runtime / 'corpus.json', '/graphs/corpus.json'), (profile_runtime / 'coverage', '/coverage'), (tile_fixture / 'snapshot', '/tiles/snapshot'), (map_assets, '/tiles/assets'), (binary, '/composition.test'), (product, '/maps-release')]
            host_args = ['docker', 'run', '--detach', '--name', host_name, '--label', label, '--network', 'container:' + search_name, '--platform', 'linux/arm64', '--pull', 'never', '--read-only', '--memory', '512m', '--memory-swap', '512m', '--cpus', '1', '--pids-limit', '128', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true', '--tmpfs', '/tmp:rw,size=32m', '--mount', 'type=volume,src=' + socket_volume + ',dst=/var/run/postgresql,readonly', '--env', 'MAPS_RELEASE_COMPOSITION_FIXTURE=owned-disposable', '--env', 'MAPS_RELEASE_MANAGED_STARTUP=owned-disposable', '--env', 'MAPS_RELEASE_COMPOSITION_GRAPH=http://' + graph_name + ':8002', '--env', 'MAPS_RELEASE_COMPOSITION_MARTIN=http://' + martin_name + ':3000']
            for source, destination in mounts:
                host_args += ['--mount', 'type=bind,src=' + str(source) + ',dst=' + destination + ',readonly']
            host_args += ['--entrypoint', '/bin/sleep', graph_image, 'infinity']
            call('start-managed-host', host_args)
            owned.append(('container', host_name))
            native_container, native_user = host_name, 'root'
        if args.workspace:
            native_argv = ['docker', 'exec', '--user', 'nominatim', search_name, '/composition.test', '-test.v', '-test.run', '^TestNativeReleaseComposition$', '-test.timeout', '40m' if args.rated_build_isolation else '16m']
            workspace_log = (out / 'native-composition.stdout').open('w')
            workspace_child = subprocess.Popen(native_argv, cwd=ROOT, env=env, stdout=workspace_log, stderr=workspace_log, start_new_session=True)
            report['commands'].append(dict(name='owned-live-workspace', argv=native_argv, owned_pid=workspace_child.pid))
            readiness = time.monotonic()
            readiness_limit = 480 if args.startup else 90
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
            if not args.build_isolation and not args.failed_import:
                argv = ['node', cli, 'test', '--config', e2e / 'release-workspace-live.config.ts']
                for project in projects:
                    argv += ['--project', project]
                if args.outages:
                    from outages import OutageController
                    outage_controller = OutageController(out / 'outages', graph_name, search_name, stamp)
                    outage_controller.start()
                    env.update(MAPS_POOL_OUTAGE_DIRECTORY=str(out / 'outages'))
                if args.search_skew:
                    argv+=['--grep','search release skew'];env['MAPS_SEARCH_SKEW']='owned-disposable'
                else:argv+=['--grep-invert','search release skew']
                listed,_=call('browser-inventory',argv+['--list','--reporter=json'],timeout=30)
                sys.path.insert(0,str(ROOT/'scripts/testing'))
                from browser_inventory import cases,verify
                planned_browser=json.loads(listed)
                report['planned_browser_cases']=len(cases(planned_browser))
                report['planned_browser_inventory_sha256']=sha(out/'browser-inventory.stdout')
                call('workspace-browser', argv, timeout=270)
                report['verified_browser_cases']=verify(planned_browser,json.loads((out/'playwright.json').read_text()))
                stats = json.loads((out / 'playwright.json').read_text())['stats']
                report['stats'] = stats
                if stats['expected'] != report['planned_browser_cases'] or any(stats.get(k) for k in ['unexpected', 'skipped', 'flaky']):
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
            if args.failed_import:
                call('failed-import-live-reads', ['python3','scripts/releasecomposition/failed_import.py','--origin',origin,'--base',args.base+'api/v1/release/','--container',search_name,'--owner-run',stamp],timeout=120)
                report['failed_import_live_reads']=json.loads((out/'failed-import-live-reads.stdout').read_text().splitlines()[-1])
                report['selection'].update(browser_executions=0,projects=[],workload='actual_failed_import_public_postal_map_reads')
            if args.build_isolation:
                workload_argv=['python3','scripts/releasecomposition/build_isolation.py','--origin',origin,'--base',args.base+'api/v1/release/']
                if args.rated_build_isolation: workload_argv+=['--rated-policy',args.rated_build_isolation,'--serving-container',search_name]
                call('candidate-build-isolation', workload_argv,timeout=2150 if args.rated_build_isolation else 330)
                report['candidate_build_isolation']=json.loads((out/'candidate-build-isolation.stdout').read_text().splitlines()[-1])
                report['selection'].update(browser_executions=0, projects=[], workload='adopted_nominal_public_load_isolation' if args.rated_build_isolation else 'local_public_build_isolation_unrated')
            if args.search_recovery:
                call('candidate-search-recovery',['python3','scripts/releasecomposition/search_recovery.py','--origin',origin,'--base',args.base+'api/v1/release/'],timeout=240)
                report['candidate_search_recovery']=json.loads((out/'candidate-search-recovery.stdout').read_text())
            urllib.request.urlopen(urllib.request.Request(origin + '/_fixture/stop', method='POST'), timeout=3).close()
            workspace_child.wait(timeout=10)
            if args.search_skew:
                call('stop-skew-peer',['docker','exec',prefix+'-skew-peer','python3','-c',"import urllib.request;urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8782/_fixture/stop',method='POST'),timeout=2).read()"])
                skew_peer.wait(timeout=10);skew_log.flush()
                if skew_peer.returncode or '--- PASS: TestNativeSearchSkewPeer' not in (out/'skew-peer.stdout').read_text():raise ValueError('native_skew_peer_incomplete')
                report['search_skew_manifests']=str((results/'search-skew-manifests.json').relative_to(out))
            workspace_log.close()
            if workspace_child.returncode:
                raise ValueError('native workspace inventory failed')
            rows = [json.loads(line) for line in (out / 'native-composition.stdout').read_text().splitlines() if line.startswith('{"authorization_present":')]
            summaries=[json.loads(line) for line in (out/'native-composition.stdout').read_text().splitlines() if line.startswith('{') and '"event":"workspace_ingress_summary"' in line]
            if len(summaries)!=1:raise ValueError('missing_complete_ingress_recording_summary')
            summary=summaries[0];count=summary['observations']
            if summary['error_kind']!='none' or not (count['received']==count['accepted']==count['written']==len(rows)) or count['write_failures']!=0:raise ValueError('incomplete_ingress_recording')
            report['fixture_ingress_recording']=summary
            public = [row for row in rows if row['public']]
            if not public or any(row['cookie_present'] or row['authorization_present'] for row in public) or (not args.build_isolation and not any(row['script'] and row['cookie_present'] for row in rows)):
                raise ValueError('live server ingress credential inventory failed')
            report['raw_ingress_credential_check'] = dict(public_requests=len(public), public_credentials=0, client_canary_seen=any(row['script'] and row['cookie_present'] for row in rows))
        else:
            call("native-composition", ["docker", "exec", "--user", native_user, native_container, "/composition.test", "-test.v", "-test.run", "^TestNativeReleaseComposition$", "-test.timeout", "5m" if args.managed_startup else "90s"], timeout=310 if args.managed_startup else 105)
        native_stdout = (out / "native-composition.stdout").read_text()
        if "--- PASS: TestNativeReleaseComposition (" not in native_stdout or "--- FAIL:" in native_stdout or "--- SKIP:" in native_stdout:
            raise ValueError("incomplete native composition inventory")
        report["cases_passed"] = [line.strip().split(" (")[0][len("--- PASS: "):] for line in native_stdout.splitlines() if line.strip().startswith("--- PASS: ")]
        report["status"] = "passed"
    except Exception as exc:
        report["errors"].append(type(exc).__name__ + ": " + str(exc))
    finally:
        if outage_controller is not None:
            try:
                report['outage_controller'] = outage_controller.close()
            except Exception:
                report['errors'].append('owned_outage_controller_cleanup_failed')
                report['status'] = 'failed'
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
        if skew_peer is not None:
            try:skew_peer.wait(timeout=10)
            except subprocess.TimeoutExpired:report['errors'].append('owned_skew_peer_did_not_exit')
        if skew_log is not None:skew_log.close()
        if workspace_log is not None:
            workspace_log.close()
        if 'preexisting_containers' in report:
            after, code = call('preexisting-containers-after', ['docker', 'ps', '--all', '--quiet', '--no-trunc'], required=False)
            mine, report['containers_ended_by_others'] = taken_away(report['preexisting_containers'], after.split(), report['commands'])
            report['preexisting_containers_preserved'] = code == 0 and not mine
            if not report['preexisting_containers_preserved']:
                report['errors'].append('preexisting_container_missing')
        for name, digest in report["inputs_sha256"].items():
            path = ROOT / name
            if not path.is_file() or sha(path) != digest:
                report["errors"].append("input drift " + name)
        if report["errors"]:
            report["status"] = "failed"
        retire_managed_executables(report, runtime)
        report["finished_at_utc"] = now()
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        report["artifacts_sha256"] = {str(path.relative_to(out)): sha(path) for path in out.rglob("*") if path.is_file()}
        (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "evidence": str((out / "report.json").relative_to(ROOT)), "elapsed_seconds": report.get("elapsed_seconds"), "errors": report["errors"]}, indent=2), flush=True)
    return report["status"] != "passed"


if __name__ == "__main__":
    raise SystemExit(main())
