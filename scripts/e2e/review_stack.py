#!/usr/bin/env python3
"""One owned `maps-review-*` stack with everything tests/e2e/maps-live needs, its five-engine runs, and its removal.

It composes the existing pieces; it does not replace them. scripts/dev/local_identity_stack.py starts the server's own compose
file with a disposable IdentityService. The scripts/dev/local_*_fixture.py scripts add areas and coverage, routing with its
analyses, postal, discovery and elevation. This script adds what they lack: verified Java inputs, the public map services, a
release address (scripts/e2e/review_release.py) and the independent map client.

  up      prepare the whole stack (Docker running, the pinned images pullable or present)
  replicas  add a second gateway and Maps edge to a stack that is up (revocation.spec.ts, XC-T001)
  publisher  add an owned publisher to a stack that is up (p05-authorization.spec.ts)
  area-coverage  select the hole and island coverage on a stack that is up (P08 checks in p05-authorization.spec.ts);
            --plain selects the routing coverage every other journey uses again
  canary    log fetches by hostile content on a stack that is up (hostile-content.spec.ts, XC-T022)
  run     run the journeys, one browser suite at a time, through scripts/e2e/maps_session.py --live-stack
  down    remove this project's containers, volumes, networks, images and files, and prove none remain
  all     up, run, down

Every input is synthetic. The origin is https://localhost:<port>, base path `/`. Nothing outside this machine is contacted
except the image registry, for pinned images that are missing.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import sha256
if __name__ == '__main__':
    os.environ.setdefault('MAPS_LIVE_COMPOSE_PROJECT', 'maps-review-live')
for folder in ('scripts/dev', 'scripts/deploy', 'scripts/publicmaps', 'scripts/basemap', 'scripts/e2e'):
    sys.path.insert(0, str(ROOT/folder))
import local_identity_stack as stack  # noqa: E402
import pins  # noqa: E402
import stack_build  # noqa: E402
import tags as browser_tags  # noqa: E402

PROJECT = stack.PROJECT
CLONES = Path.home()/'Documents/MapsDependenciesClones.nosync'
WORK = ROOT/'.tools/review-stack'
SESSIONS = ROOT/'evidence/integration/java-identity/browser'
GOROOT = ROOT/'.tools/go/go1.27.5-darwin-arm64/go'
# Not the server's 172.30.240.0/24, so a review stack and the developer's stack can exist together. A second review stack
# needs another range: Docker refuses a network that overlaps one it has, of a stopped stack too.
INGRESS_SUBNET = os.environ.get('MAPS_REVIEW_INGRESS_SUBNET', '172.30.244.0/24')
# The packaged IdentityService d377697f. Two clean exports of that commit were built with JDK 21 on 2 January 2027
# (`mvn -o package -DskipTests`) and gave this same jar; a different jar needs the same proof before its digest replaces this one.
IDENTITY_JAR_SHA256 = 'f366f3092339104156959230dbecfc4d811d4ec5e748f43ff2d83ed7772797d6'
PULLED = ('postgis', 'caddy', 'redis', 'martin', 'valhalla', 'nominatim', 'gateway')
MAP_SERVICES = ('public', 'assets', 'release-fixture')
FEATURES = ('routing', 'postal', 'discovery', 'terrain')
PROFILES = ('chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated')
SHORT, STANDARD = 'PT60S', 'PT15M'
# name -> (exact test title, credential lifetime). P15-T016 must see a credential expire; every other journey must not.
JOURNEYS = {
    'P12-T003': ('original P12-T003 layer state and public filters survive complete workflows with real identities and edit return', STANDARD),
    'P12-T004': ('original P12-T004 copies safe view links and checks current destination authority', STANDARD),
    'P06-T018': ('original P06-T018 compares public filters and private access to the fixture oracle', STANDARD),
    'P06-T027': ('original P06-T027 T028 T029 use real actors for overlay isolation committed refresh and pending style recovery', STANDARD),
    'P12-T002': ('original P12-T002 selection persists across style changes and reload', STANDARD),
    'lifecycle-area': ('real Java sign-in saves and reloads a private area then clears access across tabs', STANDARD),
    'lifecycle-route': ('real native directions save exact private paths and road notes through Java authority', STANDARD),
    'P11-T007': ('original P11-T007 retains permitted ambiguity through real coordinate reverse and map-click inputs', STANDARD),
    'P07-T034': ('original P07-T034 rejects private relation enumeration on the pinned postal pair', STANDARD),
    'P15-T004': ('original P15-T004 browser refuses cross-origin, fixed-session and logout replay mutations', STANDARD),
    'sign-in': ('real sign-in and sign-out hold the same cookie, proof and cross-tab boundaries in every engine', STANDARD),
    'P15-T016': ('original P15-T016 Identity outage fails closed and recovers on the owned stack', SHORT),
    'saved-home': ('a signed-in visitor saves Home, finds it in the search bar, goes there and leaves no trace', STANDARD),
}

# journey -> (its spec, the features it exercises). `--tag` and `--changed` choose journeys by these.
TAGS = {
    'P12-T003': ('workflows', {'map', 'areas', 'postal'}),
    'P12-T004': ('workflows', {'map', 'areas', 'postal', 'search', 'routes', 'roads', 'metadata', 'links'}),
    'P06-T018': ('overlays', {'map', 'areas', 'postal'}),
    'P06-T027': ('overlays', {'map', 'areas', 'postal'}),
    'P12-T002': ('selection', {'map', 'areas', 'postal', 'search', 'routes', 'roads', 'terrain', 'metadata'}),
    'lifecycle-area': ('lifecycle', {'areas', 'postal', 'search', 'relations', 'terrain', 'session'}),
    'lifecycle-route': ('lifecycle', {'routes', 'roads', 'metadata', 'session'}),
    'P11-T007': ('boundaries', {'areas', 'postal', 'search'}),
    'P07-T034': ('boundaries', {'areas', 'postal', 'relations'}),
    'P15-T004': ('session-security', {'session', 'areas'}),
    'sign-in': ('session-security', {'session'}),
    'P15-T016': ('session-security', {'session', 'areas'}),
    'saved-home': ('saved-home', {'session', 'search', 'routes'}),
}
# Specs in the same folder that need their own preparation and are run with maps_session.py, not from here.
OTHER_SPECS = {'hostile-content', 'metadata-revocation', 'p05-authorization', 'private-search', 'revocation'}


def affected(paths):
    """Journeys a set of changed files can affect, and the reason when that is all of them."""
    chosen = set()
    for path in paths:
        if browser_tags.UNRELATED.match(path):
            continue
        specs, tags = browser_tags.specs_of(path) if path.startswith('tests/e2e/') else None, browser_tags.feature_tags(path)
        if specs:  # a file of another suite chooses nothing here
            chosen |= {name for name, (own, _) in TAGS.items() if f'{browser_tags.LIVE}/{own}' in specs}
        elif tags:
            chosen |= {name for name, (_, has) in TAGS.items() if has & tags}
        else:
            return list(JOURNEYS), path
    return [name for name in JOURNEYS if name in chosen], None


def select(args):
    if args.changed is not None:
        paths = browser_tags.changed_files(args.changed)
        journeys, shared = affected(paths)
        for name in sorted(OTHER_SPECS):
            if f'tests/e2e/maps-live/{name}.spec.ts' in paths:
                stack.step(f'{name}.spec.ts changed but is not run from here; use maps_session.py')
        stack.step(f'changes since {args.changed}: '+(f'all journeys, because {shared} is shared' if shared else ', '.join(journeys) or 'no journey is affected'))
        return journeys
    if args.tag:
        return [name for name in JOURNEYS if TAGS[name][1] & set(args.tag)]
    return args.journey or list(JOURNEYS)


def docker(*args, check=True, timeout=120):
    result = subprocess.run(['docker', *map(str, args)], capture_output=True, text=True, timeout=timeout)
    if check and result.returncode:
        raise SystemExit(f'docker {args[0]} {args[1] if len(args) > 1 else ""} failed: {result.stderr.strip()[-300:]}')
    return result.stdout.strip() if result.returncode == 0 else ''


def require_review_project():
    if not re.fullmatch(r'maps-review-[a-z0-9]+', PROJECT):
        raise SystemExit('review_stack.py only ever prepares or removes a maps-review-<id> project')


def labelled(kind, project=None):
    command = {'container': ('ps', '-aq'), 'volume': ('volume', 'ls', '-q'), 'network': ('network', 'ls', '-q')}[kind]
    return docker(*command, '--filter', 'label=com.docker.compose.project='+(project or PROJECT)).split()


def feature_volumes():
    """The fixtures create these outside compose, so they carry the fixtures' own label."""
    names = [f'{PROJECT}-{feature}-inputs' for feature in ('routing', 'postal', 'discovery')]
    present = docker('volume', 'ls', '-q', '--filter', 'label=maps.local.feature').split()
    return [name for name in names if name in present]


def own_images():
    return [f'{PROJECT}-{name}' for name in ('identity:current', 'maps:current', 'public:current', 'assets:current', 'routing:local', 'discovery:local')]


def foreign_containers():
    """Containers of this project name that another checkout's compose files started."""
    found = []
    for container in labelled('container'):
        files = docker('inspect', '--format', '{{index .Config.Labels "com.docker.compose.project.config_files"}}', container)
        if not files or not all(Path(name).is_relative_to(ROOT) for name in files.split(',')):
            found.append(container)
    return found


def residue():
    images = docker('image', 'ls', '--format', '{{.Repository}}:{{.Tag}}').splitlines()
    return {'containers': labelled('container'), 'volumes': labelled('volume')+feature_volumes(), 'networks': labelled('network'),
            'images': [name for name in own_images() if name in images],
            'files': [str(path.relative_to(ROOT)) for path in (stack.RUNTIME, WORK) if path.exists()]}


# ---------------------------------------------------------------- inputs

def routing_runtime(named=None):
    """The newest directions probe runtime whose sealed synthetic graph names the engine this checkout runs."""
    engine = json.loads((ROOT/'config/toolchain/native-road-sdk.json').read_text())['engine_identity']
    for runtime in [named] if named else sorted((ROOT/'.tools/P09/directions').glob('*'), reverse=True):
        manifest = runtime/'g4/manifest.json'
        if manifest.is_file() and (runtime/'corpus.json').is_file() and json.loads(manifest.read_text())['engine_image'] == engine:
            return runtime
    raise SystemExit(f'no sealed synthetic routing graph for {engine}; run python3 scripts/directions/probe.py')


def required_inputs(retained):
    """Everything git ignores that a later step needs, so an incomplete worktree is refused in the first second."""
    return [retained/'discovery/candidate/manifest.json',
            GOROOT/'bin/go', ROOT/'.tools/mapassets/glyphs', ROOT/'.tools/playwright-browsers', ROOT/'.tools/labouffe-ui',
            ROOT/'apps/web/node_modules', ROOT/'tests/e2e/node_modules']


def stand_ins(values):
    """NAME=IMAGE pairs for pinned images that may not be pulled. Each must be one the stack uses, and be here already."""
    chosen = dict(value.split('=', 1) for value in values or [])
    for name, image in chosen.items():
        if name not in PULLED or not docker('image', 'inspect', '--format', '{{.Id}}', image, check=False):
            raise SystemExit(f'--stand-in {name}={image}: not an image this stack uses, or not on this machine')
    return chosen


def pull_missing(registry_config, chosen):
    found, failures = pins.load()
    if failures:
        raise SystemExit('; '.join(failures))
    for name in PULLED:
        image = pins.reference(name, found[name])
        if name not in chosen and not docker('image', 'inspect', '--format', '{{.Id}}', image, check=False):
            stack.step(f'pulling the pinned {name} image')
            # Only the pull uses the pull-only login: that folder has no build or compose plugin.
            docker(*(('--config', registry_config) if registry_config.is_dir() else ()), 'pull', '--quiet', image, timeout=900)
    return {name: pins.reference(name, found[name]) for name in PULLED} | chosen


def java_sources():
    """Clean checkouts of exactly the deployed Java commits, cloned from the local dependency clones."""
    commits = json.loads((ROOT/'deploy/java-integration.json').read_text())
    workspace = WORK/'java'
    for name in ('IdentityService', 'ApiGateway', 'Deployment'):
        target = workspace/name
        if not target.exists():
            stack.run('git', 'clone', '--quiet', '--no-checkout', '--shared', CLONES/name, target)
            stack.run('git', '-C', target, 'checkout', '--quiet', '--detach', commits[name])
    return workspace, commits


def identity_jar(path):
    if not path.is_file() or sha256(path) != IDENTITY_JAR_SHA256:
        raise SystemExit(f'{path} is not the verified IdentityService jar; rebuild it from deploy/java-integration.json\'s commit, '
                         'prove its classes match that source, and update IDENTITY_JAR_SHA256')
    return path


def public_data(origin, archive_report):
    """The synthetic basemap snapshot and display bundle, built from this checkout and bound to this origin."""
    import archive_run
    from pack import pack
    # By file: scripts/basemap has a build.py too.
    spec = importlib.util.spec_from_file_location('mapassets_build', ROOT/'scripts/mapassets/build.py')
    assets = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(assets)
    try:
        report = archive_run.resolve(archive_report, ROOT)
    except ValueError as missing:
        raise SystemExit(str(missing)) from None
    with tempfile.TemporaryDirectory(prefix='maps-review-public-') as raw:
        source = Path(raw)
        for name in ('public-maps', 'map-assets'):
            (source/name).mkdir()
        pack(report.parent/'archive/basemap.mbtiles', ROOT/'pipelines/basemap/schema.v1.json', source/'public-maps/snapshot')
        assets.build(source/'map-assets/bundle')
        prepared = stack_build.prepare(source, stack.RUNTIME, origin)
    return {**prepared, 'archive_report': str(report.relative_to(ROOT))}


# ---------------------------------------------------------------- stack

def overlay(images, lifetime=STANDARD):
    """What this project changes in the server's compose file. Budgets and lifetimes here are the fixture's, not the product's."""
    return {
        'services': {
            # Every actor and engine shares one address, and loopback has no round trip: one page load already passes the
            # product's 100 public requests a second for one client, and the matrix its 30 sign-ins an hour.
            'gateway': {'environment': {'MAPS_GATEWAY_TRUSTED_PROXIES': INGRESS_SUBNET, 'MAPS_GATEWAY_SIGN_IN_CLIENT_RPH': '600',
                                        'MAPS_GATEWAY_PUBLIC_CLIENT_RPS': '900'}},
            'identity': {'environment': {'IDENTITY_MAPS_CREDENTIALLIFETIME': lifetime}},
            'release-fixture': {
                'image': images['nominatim'], 'entrypoint': ['python3', '/review_release.py'], 'user': '65534:65534',
                'read_only': True, 'cap_drop': ['ALL'], 'security_opt': ['no-new-privileges:true'], 'pids_limit': 64, 'mem_limit': '128m',
                'networks': {'app': {'aliases': ['release']}}, 'tmpfs': ['/state:rw,noexec,nosuid,size=1m,uid=65534,gid=65534'],
                'volumes': [f'{ROOT}/scripts/e2e/review_release.py:/review_release.py:ro'],
                'healthcheck': {'test': ['CMD', 'python3', '-c', "import urllib.request as u;u.urlopen('http://127.0.0.1:8794/healthz',timeout=2)"],
                                'interval': '3s', 'timeout': '4s', 'retries': 20},
            },
        },
        'networks': {'ingress': {'ipam': {'config': [{'subnet': INGRESS_SUBNET}]}}},
    }


def write_overlay(value):
    stack.REVIEW_OVERLAY.write_text(json.dumps(value, indent=2)+'\n')


def set_environment(updates):
    path = stack.RUNTIME/'compose.env'
    lines = [line for line in path.read_text().splitlines() if line.split('=', 1)[0] not in updates]
    path.write_text('\n'.join(lines)+'\n'+''.join(f'{key}={value}\n' for key, value in updates.items()))
    path.chmod(0o600)


def compose(*args, timeout=200):
    return stack.run(*stack.compose_command(), *args, timeout=timeout)


def second_edge(services):
    """The compose services of a second gateway and Maps edge, from the first pair's own resolved settings. The new pair
    meets on a network of its own, so neither gateway can reach the other's edge."""
    pair = {}
    for name in ('edge', 'gateway'):
        copied = json.loads(json.dumps({key: value for key, value in services[name].items() if key not in ('depends_on', 'ports')}))
        networks = {key: value for key, value in copied['networks'].items() if key != 'app'}
        pair[f'{name}-b'] = {**copied, 'networks': {**networks, 'app-b': {'aliases': [name]}}}
    return pair


def routed_twice(caddyfile):
    """The front door sends a private overlay read to the edge the request names, and says which one answered."""
    normal = '   reverse_proxy gateway:8080\n'
    if caddyfile.count(normal) != 1:
        raise SystemExit('the front door no longer sends requests to the gateway in one place')
    return caddyfile.replace(normal, """   @second {
    path /api/v1/resources/*
    header X-Maps-Review-Replica edge-b
   }
   handle @second {
    header X-Maps-Review-Replica edge-b
    reverse_proxy gateway-b:8080 {
     header_up -X-Maps-Review-Replica
    }
   }
   handle {
    header X-Maps-Review-Replica edge
    reverse_proxy gateway:8080 {
     header_up -X-Maps-Review-Replica
    }
   }
""")


def replicas(args):
    """Adds the second pair XC-T001 needs to a stack that is up."""
    services = json.loads(compose('config', '--format', 'json'))['services']
    value = json.loads(stack.REVIEW_OVERLAY.read_text())
    value['services'].update(second_edge(services))
    value['networks']['app-b'] = {'internal': True}
    path = stack.RUNTIME/'Caddyfile'
    # In place: the running front door has this very file mounted.
    path.write_text(routed_twice(path.read_text()))
    write_overlay(value)
    stack.REVIEW_OVERLAY.chmod(0o600)
    stack.step('adding a second gateway and Maps edge')
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '180', 'edge-b', 'gateway-b', timeout=240)
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '60', '--force-recreate', 'proxy')


def publisher_settings(value, subject):
    """The one account Identity lets publish, and where its second factor is; the product ships with neither."""
    value['services']['identity']['environment'].update({
        'IDENTITY_MAPS_PUBLISHERSUBJECT': subject, 'IDENTITY_MAPS_PUBLISHERPASSWORDFILE': '/run/maps-publisher/password-hash'})
    value['services']['identity']['volumes'] = ['publisher_factor:/run/maps-publisher:ro']
    value.setdefault('volumes', {})['publisher_factor'] = {}
    return value


def publisher(args):
    """Gives a stack that is up what p05-authorization.spec.ts needs: an owned publisher with a second factor, and the
    publication and machine export switches."""
    login = {'subject': str(uuid.uuid4()), 'phone': '9000'+str(secrets.randbelow(1000000)).zfill(6), 'password': secrets.token_urlsafe(28)}
    control = ROOT/'.tools/p05-complete/control'
    control.mkdir(parents=True, exist_ok=True)
    file = control/'publisher-login.json'
    file.unlink(missing_ok=True)
    with open(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as out:
        json.dump(login, out)
    for name, switch in (('java-adapter', 'reviewed_machine_exports'), ('routing-config', 'reviewed_road_publication'), ('areas-config', 'record_publication')):
        path = stack.PRIVATE/f'{name}.json'
        path.write_text(json.dumps(json.loads(path.read_text()) | {switch: True}))
    stack.step('adding an owned publisher with a second factor')
    hashed = stack.run('/usr/sbin/htpasswd', '-niBC', '12', 'fixture', input=login['password']+'\n').strip().split(':', 1)[1]
    write_overlay(publisher_settings(json.loads(stack.REVIEW_OVERLAY.read_text()), login['subject']))
    stack.REVIEW_OVERLAY.chmod(0o600)
    volume, image = f'{PROJECT}_publisher_factor', docker('inspect', '--format', '{{.Image}}', f'{PROJECT}-database-1')
    docker('volume', 'create', '--label', f'com.docker.compose.project={PROJECT}', '--label', 'com.docker.compose.volume=publisher_factor', volume)
    stack.run('docker', 'run', '--rm', '--interactive', '--pull', 'never', '--network', 'none', '--user', '0',
              '--mount', f'type=volume,src={volume},dst=/factor', '--entrypoint', '/bin/sh', image, '-c',
              'umask 077; cat > /factor/password-hash && chown 1000:1000 /factor/password-hash', input=hashed+'\n')
    stack.run(*stack.compose_command(), 'exec', '--no-TTY', 'identity-database', 'sh', '-c',
              'exec psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"',
              input=f"INSERT INTO users(id,phone_number) VALUES ('{login['subject']}','{login['phone']}');")
    compose('run', '--rm', '--no-deps', 'secrets-init')
    edges = [name for name in ('edge', 'edge-b') if name in json.loads(compose('config', '--format', 'json'))['services']]
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '180', '--force-recreate', 'identity', *edges, timeout=240)


HOLE_COVERAGE = '91000000-0000-4000-8000-000000000108'
PLAIN_COVERAGE = '91000000-0000-4000-8000-000000000030'


def hole_coverage_sql(raw):
    """The self-authored coverage of tests/fixtures/areas/geometry.json (its bytes in `raw`), with its hole and its island."""
    regions, one = json.loads(raw)['coverage'], HOLE_COVERAGE
    rows = [f"INSERT INTO spatial.postal_releases VALUES('{one}','IN','synthetic','{one}','{one}','{one}',false,false) ON CONFLICT DO NOTHING;",
            f"INSERT INTO spatial.postal_sources(release_id,role,source_id,source_sha256) VALUES('{one}','coverage',"
            f"'owned-area-geometry-fixture','{hashlib.sha256(raw).hexdigest()}') ON CONFLICT DO NOTHING;"]
    for region in regions:
        if not re.fullmatch('[a-z]+', region['id']) or region['purpose'] not in ('product_supported', 'political_display'):
            raise ValueError('unexpected coverage region')
        rows.append(f"INSERT INTO spatial.postal_coverage VALUES('{one}','{region['id']}','{region['purpose']}',public.ST_Multi("
                    f"public.ST_SetSRID(public.ST_GeomFromGeoJSON('{json.dumps(region['geometry'])}'),4326))) ON CONFLICT DO NOTHING;")
    return 'BEGIN;\n'+'\n'.join(rows)+'\nCOMMIT;\n'


def area_coverage(args):
    """Selects which coverage the areas of a stack that is up are cut by. The hole and island one is loaded when first selected."""
    release = PLAIN_COVERAGE if args.plain else HOLE_COVERAGE
    psql = (*stack.compose_command(), 'exec', '--no-TTY', 'database', 'psql', '-X', '-q', '-At', '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap', '-d', 'maps')
    if not args.plain:
        stack.run(*psql, input=hole_coverage_sql((ROOT/'tests/fixtures/areas/geometry.json').read_bytes()))
        loaded = stack.run(*psql, input=("SELECT string_agg(region_id||':'||public.ST_NumGeometries(canonical)||':'||public.ST_NumInteriorRings("
                                         "public.ST_GeometryN(canonical,1)),',' ORDER BY region_id) FROM spatial.postal_coverage "
                                         f"WHERE release_id='{HOLE_COVERAGE}';")).strip()
        if loaded != 'east:1:0,island:1:0,north:1:0,political:1:0,west:1:1':
            raise SystemExit(f'the hole and island coverage is not what the fixture says: {loaded}')
    path = stack.PRIVATE/'areas-config.json'
    path.write_text(json.dumps(json.loads(path.read_text()) | {'coverage_release': release}))
    stack.step(f'selecting area coverage {release}')
    compose('run', '--rm', '--no-deps', 'secrets-init')
    edges = [name for name in ('edge', 'edge-b') if name in json.loads(compose('config', '--format', 'json'))['services']]
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '180', '--force-recreate', *edges, timeout=240)


def with_canary(caddyfile, recipe):
    """The front door also answers, and alone logs, the address hostile content would fetch if it ever ran."""
    start = '{$MAPS_PUBLIC_HOST} {\n'
    if caddyfile.count(start) != 1 or recipe in caddyfile:
        raise SystemExit('the front door has no single site to add the canary to')
    return caddyfile.replace(start, start+recipe)


def canary(args):
    """Adds the fetch canary XC-T022 needs to a stack that is up."""
    path = stack.RUNTIME/'Caddyfile'
    path.write_text(with_canary(path.read_text(), (ROOT/'tests/fixtures/local-stack/hostile-content-caddy.conf').read_text()))
    stack.step('adding the fetch canary')
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '60', '--force-recreate', 'proxy')


def map_images():
    built = {}
    for name, dockerfile in (('public', 'Dockerfile'), ('assets', 'Dockerfile.assets')):
        with tempfile.TemporaryDirectory(prefix='maps-review-go-') as out:
            binary = Path(out)/f'maps-{name}'
            stack.run(GOROOT/'bin/go', 'build', '-trimpath', '-o', binary, f'./cmd/maps-{name}',
                      env={**stack.go_environment(), 'GOOS': 'linux', 'GOARCH': 'arm64'})
            built[name] = f'{PROJECT}-{name}:current'
            stack.image_from(ROOT/'deploy/publicmaps'/dockerfile, {f'maps-{name}': binary}, built[name])
    return built


def map_services(images):
    stack.step('starting the public map services and the release address')
    password = secrets.token_hex(32)
    # The same capability the deployment gives its Martin role (scripts/deploy/stack.py), and no other.
    sql = ("SET log_statement='none';"
           f"CREATE ROLE martin_local LOGIN NOINHERIT PASSWORD '{password}';GRANT maps_martin TO martin_local;"
           'GRANT CONNECT ON DATABASE maps TO martin_local;GRANT USAGE ON SCHEMA tiles_public TO martin_local;'
           'GRANT EXECUTE ON FUNCTION tiles_public.public_fixture(integer,integer,integer,json) TO martin_local;')
    stack.run(*stack.compose_command(), 'exec', '--no-TTY', 'database', 'psql', '-X', '-q', '-v', 'ON_ERROR_STOP=1',
              '-U', 'maps_bootstrap', '-d', 'maps', input=sql)
    built = map_images()
    # Compose resolves every map-data service once one of them is named, so the national ones need a real, empty path.
    empty = stack.RUNTIME/'not-national'
    empty.mkdir(exist_ok=True)
    set_environment({'MAPS_PUBLIC_IMAGE': built['public'], 'MAPS_ASSETS_IMAGE': built['assets'], 'MAPS_MARTIN_IMAGE': images['martin'],
                     'MAPS_MARTIN_DSN': f'postgres://martin_local:{password}@database:5432/maps?sslmode=verify-full',
                     'MAPS_BASEMAP_DIR': stack.RUNTIME/'public-maps/snapshot', 'MAPS_NATIONAL_DIR': empty, 'MAPS_SEARCH_DIR': empty})
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '90', 'martin')
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '90', *MAP_SERVICES)


def features(retained, routing, chosen):
    """The existing fixture scripts, in dependency order."""
    options = {'routing': ['--analyses', '--retained-runtime', routing], 'discovery': ['--retained-runtime', retained/'discovery',
                                                                                                     *(['--nominatim-image', chosen['nominatim']] if 'nominatim' in chosen else [])]}
    for name in FEATURES:
        stack.step(f'adding the {name} fixture')
        stack.run(sys.executable, ROOT/f'scripts/dev/local_{name}_fixture.py', *options.get(name, []),
                  env={'GOROOT': str(GOROOT)}, timeout=600)


def independent_client(origin, prepared):
    """examples/public-map-client at the address the journeys open. After the last web build, which empties the folder."""
    stack.step('building the independent map client')
    target = stack.RUNTIME/'web/owned-overlay-client'
    stack.run('node_modules/.bin/vite', 'build', '--config', ROOT/'tests/e2e/independent-vite.config.ts', '--outDir', target, '--emptyOutDir',
              cwd=ROOT/'apps/web', env={'MAPS_PUBLIC_BASE': '/owned-overlay-client/'})
    styles = {name: f'{origin}/assets/{prepared["release"]}/styles/{name}.json' for name in ('streets', 'dark')}
    (target/'config.json').write_text(json.dumps({'tilejson': prepared['tile_url'], 'styles': styles,
                                                  'private_overlay_url': '/api/v1/areas/overlay/0/0/0'}, indent=2)+'\n')


def fetch(origin, path):
    import ssl
    context = ssl.create_default_context()
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    try:
        with urllib.request.urlopen(origin+path, context=context, timeout=15) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as refused:
        return refused.code, refused.read()


def verify(origin, prepared):
    """Each prerequisite answers through the real proxy and gateway before any browser starts."""
    stack.step('checking every prerequisite through the proxy and gateway')
    attach(False)
    checks = {
        '/': (200, b'<div id="root">'), '/owned-overlay-client/index.html': (200, b'owned-overlay-client/assets/'),
        '/owned-overlay-client/config.json': (200, b'private_overlay_url'),
        prepared['release_url'].removeprefix(origin): (200, b'styles'), prepared['tile_url'].removeprefix(origin): (200, b'tiles'),
        '/terrain/capabilities.json': (200, b'Owned analytic elevation fixture'), '/api/v1/release/bootstrap': (404, b'NOT_FOUND'),
        '/api/v1/countries/IN/postal-codes/123456': (200, b'"synthetic"'), '/api/v1/routes/capabilities': (200, b'"profile":"car"'),
        '/api/v1/search?q=Meridian%20Test%20Cafe&lang=en&limit=10': (200, b'osm:node:101'), '/api/v1/areas': (401, b'')}
    failed = {}
    for path, (status, content) in checks.items():
        seen, body = fetch(origin, path)
        if seen != status or content.replace(b' ', b'') not in body.replace(b' ', b''):
            failed[path] = seen
    attach(True)
    try:
        status, body = fetch(origin, '/api/v1/release/v1/context')
        services = json.loads(body)['services'] if status == 200 else {}
        for service, path in (('search', 'search?q=Meridian%20Test%20Cafe&lang=en&limit=10'), ('postal', '123456'), ('graph', 'capabilities')):
            seen = fetch(origin, services[service]+path)[0] if service in services else status
            if seen != 200:
                failed['release '+service] = seen
    finally:
        attach(False)
    if failed:
        raise SystemExit('prerequisites not ready: '+json.dumps(failed))


def attach(attached):
    docker('exec', f'{PROJECT}-release-fixture-1', *(('touch', '/state/attached') if attached else ('rm', '-f', '/state/attached')))


def credentials(lifetime):
    """Give IdentityService this credential lifetime and wait for it, also after a run that was stopped while it restarted."""
    value = json.loads(stack.REVIEW_OVERLAY.read_text())
    current = value['services']['identity']['environment']
    if current['IDENTITY_MAPS_CREDENTIALLIFETIME'] != lifetime:
        stack.step(f'restarting IdentityService with {lifetime} credentials')
        current['IDENTITY_MAPS_CREDENTIALLIFETIME'] = lifetime
        write_overlay(value)
    # A stopped replacement leaves a second container, or one under a prefixed name; Compose would keep that name.
    found = docker('ps', '--all', '--filter', f'label=com.docker.compose.project={stack.PROJECT}',
                   '--filter', 'label=com.docker.compose.service=identity', '--format', '{{.Names}}').split()
    if found != [stack.PROJECT+'-identity-1']:
        compose('rm', '--stop', '--force', 'identity')
    compose('up', '--no-deps', '--detach', '--wait', '--wait-timeout', '150', 'identity')  # recreates it only when changed


def diagnostics(folder):
    folder.mkdir(parents=True, exist_ok=True)
    states = {}
    for container in labelled('container'):
        name = docker('inspect', '--format', '{{.Name}}', container).lstrip('/')
        states[name] = json.loads(docker('inspect', '--format', '{{json .State}}', container))
        logs = subprocess.run(['docker', 'logs', '--tail', '80', container], capture_output=True, text=True, timeout=30)
        (folder/f'{name}.log').write_text(logs.stdout+logs.stderr)
    (folder/'states.json').write_text(json.dumps(states, indent=2)+'\n')
    for name in ('last-failure.log', 'routing-attempts', 'postal-attempts', 'discovery/failures', 'terrain-attempts'):
        source = stack.RUNTIME/name
        if source.is_file():
            shutil.copyfile(source, folder/source.name)
        elif source.is_dir():
            shutil.copytree(source, folder/name.replace('/', '-'), dirs_exist_ok=True)


def evidence(kind):
    return ROOT/'evidence/P12/review-stack'/f'{datetime.datetime.now(datetime.timezone.utc):%Y%m%dT%H%M%S.%fZ}-{kind}'


def up(args):
    require_review_project()
    if stack.STATE.exists() or any(residue().values()):
        raise SystemExit(f'{PROJECT} or this checkout\'s local stack already exists; run `down` first')
    missing = [str(path) for path in required_inputs(args.retained) if not path.exists()]
    if missing:
        raise SystemExit('missing before anything was started:\n  '+'\n  '.join(missing))
    jar, routing = identity_jar(args.identity_jar), routing_runtime(args.routing_runtime)
    origin, started = f'https://localhost:{args.port}', time.monotonic()
    os.environ['PATH'] = f'{GOROOT}/bin{os.pathsep}{os.environ["PATH"]}'
    os.environ['VITE_MAPS_RESOURCE_OBSERVER'] = 'owned-test'
    chosen = stand_ins(args.stand_in)
    images = pull_missing(args.registry_config, chosen)
    stack.RUNTIME.mkdir(mode=0o700, parents=True)
    try:
        workspace, commits = java_sources()
        prepared = public_data(origin, args.archive_report)
        write_overlay(overlay(images))
        stack.up(argparse.Namespace(workspace=workspace, port=args.port, java_home=args.java_home, go=GOROOT/'bin/go',
                                    gateway_image=images['gateway'], identity_jar=jar, proxy_image=chosen.get('caddy'),
                                    identity_cache_image=chosen.get('redis')))
        map_services(images)
        features(args.retained, routing, chosen)
        independent_client(origin, prepared)
        verify(origin, prepared)
    except BaseException:
        folder = evidence('failed-setup')
        diagnostics(folder)
        print(f'setup failed; states and logs in {folder.relative_to(ROOT)}', flush=True)
        if not args.keep:
            down(args)
        raise
    running = {name: docker('inspect', '--format', '{{.Image}}', name)
               for name in sorted(docker('inspect', '--format', '{{.Name}}', *labelled('container')).replace('/', '').split())}
    receipt = {'status': 'ready', 'project': PROJECT, 'origin': origin, 'base': '/', 'synthetic': True, 'production_admitted': False,
               'maps_commit': stack.run('git', 'rev-parse', 'HEAD').strip(), 'uncommitted': stack.run('git', 'status', '--porcelain').splitlines(),
               'java': commits, 'identity_jar_sha256': IDENTITY_JAR_SHA256, 'gateway_image': images['gateway'], 'stand_ins': chosen, 'containers': running,
               'public_data': prepared, 'elapsed_s': round(time.monotonic()-started)}
    folder = evidence('setup')
    folder.mkdir(parents=True)
    for path in (folder/'receipt.json', stack.RUNTIME/'review.json'):
        path.write_text(json.dumps(receipt, indent=2)+'\n')
    stack.step(f'ready in {receipt["elapsed_s"]} s: {origin}; receipt {folder.relative_to(ROOT)}/receipt.json')


# ---------------------------------------------------------------- journeys

def outcome(folder, title, profile):
    """Pass or fail read from Playwright's own report, never from an exit code alone."""
    raw = folder/'playwright.json'
    if not raw.is_file():
        return {'result': 'not_run', 'error': 'no Playwright report'}
    found = []
    def walk(suite):
        for spec in suite.get('specs', []):
            found.extend((spec['title'], test) for test in spec['tests'])
        for child in suite.get('suites', []):
            walk(child)
    report = json.loads(raw.read_text())
    walk(report)
    if len(found) != 1 or found[0][0] != title or found[0][1]['projectName'] != profile or len(found[0][1]['results']) != 1:
        return {'result': 'not_run', 'error': f'expected one attempt of one test, found {len(found)}'}
    result = found[0][1]['results'][0]
    passed = found[0][1]['status'] == 'expected' and result['status'] == 'passed' and not report.get('errors')
    message = re.sub(r'\x1b\[[0-9;]*m', '', (result.get('error') or {}).get('message', ''))
    again = [note['description'] for note in found[0][1].get('annotations', []) if note['type'] == 'body-read-again']
    return {'result': 'passed' if passed else 'failed', 'duration_ms': result['duration'], 'bodies_read_again': again, **({} if passed else {'error': message[:600]})}


def run(args):
    require_review_project()
    if not (stack.RUNTIME/'review.json').is_file():
        raise SystemExit('no prepared review stack; run `up` first')
    receipt = json.loads((stack.RUNTIME/'review.json').read_text())
    profiles, journeys = args.profile or PROFILES, select(args)
    if not journeys:
        return True
    folder = evidence('journeys')
    folder.mkdir(parents=True)
    rows = []
    # Grouped by credential lifetime inside each engine, so IdentityService restarts at most twice for one engine.
    for profile in profiles:
        for name in sorted(journeys, key=lambda n: JOURNEYS[n][1] == SHORT):
            title, lifetime = JOURNEYS[name]
            credentials(lifetime)
            attach(False)
            stack.step(f'{profile}: {name}')
            earlier = set(SESSIONS.glob('*/report.json'))
            result = subprocess.run([sys.executable, str(ROOT/'scripts/e2e/maps_session.py'), '--live-stack', '--origin', receipt['origin'],
                                     '--project', profile, '--grep', re.escape(title)+'$', '--budget-seconds', '420'],
                                    cwd=ROOT, capture_output=True, text=True, timeout=600)
            report = sorted(set(SESSIONS.glob('*/report.json'))-earlier)  # written for a failed run too
            row = {'profile': profile, 'journey': name, 'title': title, 'credential_lifetime': lifetime, 'exit_code': result.returncode}
            if report:
                row |= {'evidence': str(report[-1].parent.relative_to(ROOT)), **outcome(report[-1].parent, title, profile)}
            else:
                row |= {'result': 'not_run', 'error': (result.stderr or result.stdout).strip()[-600:]}
            if row['result'] == 'passed' and result.returncode:
                row |= {'result': 'failed', 'error': 'the runner refused the evidence: '+(result.stderr or result.stdout).strip()[-400:]}
            rows.append(row)
            counts = {p: {r: sum(row['profile'] == p and row['result'] == r for row in rows) for r in ('passed', 'failed', 'not_run')}
                      for p in dict.fromkeys(row['profile'] for row in rows)}
            (folder/'summary.json').write_text(json.dumps({'stack': receipt, 'base': '/', 'counts': counts, 'rows': rows}, indent=2)+'\n')
            stack.step(f'{profile}: {name} {row["result"]}')
            if row['result'] != 'passed':
                diagnostics(folder/f'{profile}-{name}')
    credentials(STANDARD)
    print(json.dumps({'summary': str((folder/'summary.json').relative_to(ROOT)), 'counts': counts}))
    return all(row['result'] == 'passed' for row in rows)


# ---------------------------------------------------------------- removal

def down(_):
    require_review_project()
    foreign = foreign_containers()
    if foreign:
        raise SystemExit(f'{PROJECT} containers were started from another checkout; nothing removed')
    if (stack.RUNTIME/'compose.env').is_file():
        env = stack.RUNTIME/'compose.env'
        # An interrupted fixture can name a volume it never created; the stack's own `down` would stop there.
        missing = [f'MAPS_{prefix}_{feature.upper()}_INPUTS' for prefix, feature in (('SYNTHETIC', 'routing'), ('SYNTHETIC', 'postal'), ('LOCAL', 'discovery'))
                   if f'{PROJECT}-{feature}-inputs' not in feature_volumes()]
        env.write_text(''.join(line+'\n' for line in env.read_text().splitlines() if line.split('=', 1)[0] not in missing))
        os.environ['COMPOSE_PROFILES'] = 'map-data'
        try:
            stack.down(None)
        finally:
            del os.environ['COMPOSE_PROFILES']
    else:
        stack.remove_runtime()
    for volume in feature_volumes():
        docker('volume', 'rm', volume)
    present = residue()['images']
    if present:
        docker('image', 'rm', *present)
    if WORK.exists():
        shutil.rmtree(WORK)
    left = residue()
    folder = evidence('removed')
    folder.mkdir(parents=True)
    (folder/'receipt.json').write_text(json.dumps({'project': PROJECT, 'remaining': left, 'passed': not any(left.values())}, indent=2)+'\n')
    if any(left.values()):
        raise SystemExit('owned resources remain: '+json.dumps(left))
    stack.step(f'{PROJECT}: nothing remains; receipt {folder.relative_to(ROOT)}/receipt.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['up', 'replicas', 'publisher', 'area-coverage', 'canary', 'run', 'down', 'all'])
    parser.add_argument('--port', type=int, default=8444)
    parser.add_argument('--profile', action='append', choices=PROFILES)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--journey', action='append', choices=list(JOURNEYS))
    choice.add_argument('--tag', action='append', choices=sorted(set().union(*(has for _, has in TAGS.values()))), help='journeys that exercise this feature')
    choice.add_argument('--changed', nargs='?', const='main', metavar='BASE', help='journeys affected by the files changed since BASE (default main)')
    parser.add_argument('--archive-report', help='a current W01 build-a/report.json; default the newest current one')
    parser.add_argument('--retained', type=Path, default=CLONES/'MapsService/.tools/local-identity', help='holds the retained sealed synthetic search index in discovery/')
    parser.add_argument('--routing-runtime', type=Path, help='a directions probe runtime (g4/ and corpus.json); default the newest current one')
    parser.add_argument('--identity-jar', type=Path, default=CLONES/'IdentityService/target/identity-service-0.0.1-SNAPSHOT.jar')
    parser.add_argument('--registry-config', type=Path, default=ROOT/'.tools/ocir-docker', help='docker config folder holding the pull-only registry login')
    parser.add_argument('--stand-in', action='append', metavar='NAME=IMAGE', help='use this image, already here, for a pinned one that may not be pulled; the receipt names it (scripts/e2e/review_local_images.py)')
    parser.add_argument('--java-home', type=Path, default=Path('/opt/homebrew/opt/openjdk@21'))
    parser.add_argument('--plain', action='store_true', help='with area-coverage: select the routing coverage again')
    parser.add_argument('--keep', action='store_true', help='leave a failed setup in place for diagnosis')
    args = parser.parse_args()
    if args.action == 'all':
        up(args)
        try:
            return 0 if run(args) else 1
        finally:
            down(args)
    return 1 if {'up': up, 'replicas': replicas, 'publisher': publisher, 'area-coverage': area_coverage, 'canary': canary, 'run': run, 'down': down}[args.action](args) is False else 0


if __name__ == '__main__':
    sys.exit(main())
