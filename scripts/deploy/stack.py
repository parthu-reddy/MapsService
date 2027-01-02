#!/usr/bin/env python3
"""Run the Maps stack on the deployment target from the registry images pinned in deploy/pins/ (pins.py).

  python3 scripts/deploy/stack.py configure [--check|--expect-noop] [--fixtures DIR]
                                            # send non-secret configuration, the map-data fixtures and the web build
  python3 scripts/deploy/stack.py web       # only prepare the map data and the web build of HEAD: no pins, no server
  python3 scripts/deploy/stack.py up        # one secrets pass; pull the pinned images, copy maps-db out of the tools image, start
  python3 scripts/deploy/stack.py images    # every running container has its pinned digest and linux/arm64
  python3 scripts/deploy/stack.py verify    # through https://<public_hostname>: Cloudflare edge, origin lock;
                                            # on the VM: labouffe identity reachable over mTLS, strangers refused, no stand-in
  python3 scripts/deploy/stack.py status | down | secrets [--check]
  python3 scripts/deploy/stack.py deploy [--expect-noop] [--rollback IMAGE]   # Phase 11: every stage, reusing unchanged ones
  python3 scripts/deploy/stack.py reconcile [--apply] | prune [--apply] | backup [--local] | backup-schedule
  python3 scripts/deploy/stack.py backup-fetch NAME|latest | restore-check NAME|latest [--local] | reboot-check

Images are built only by .github/workflows/publish-images.yml. The web build and certificate helpers are imported from
scripts/dev/local_identity_stack.py (CP-045). Exit codes: 0 ok, 2 a check failed (named), 1 error.
"""
import argparse
import base64
import concurrent.futures
import contextlib
import hashlib
import gzip
import http.client
import json
import re
import secrets
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'dev'))
import remote  # noqa: E402
import pins  # noqa: E402
import cloudflare_ranges  # noqa: E402
import origin_certificate  # noqa: E402
import origin_probe  # noqa: E402
import stack_build  # noqa: E402
import national_services  # noqa: E402
import operate  # noqa: E402
import local_identity_stack as lis  # noqa: E402

ROOT = remote.ROOT
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import stamp
CONFIG = ROOT/'config/deploy/oracle-staging.json'
RUNTIME = ROOT/'.tools/deploy/oracle-staging'


class CheckFailed(Exception):
    pass


def load_config():
    return json.loads(CONFIG.read_text())


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Timings:
    """Where a deploy's time goes. A part opened inside another takes its time from it, so parts never overlap and their
    sum never exceeds the whole. A part that raises keeps its time."""

    def __init__(self):
        self.started = self.mark = time.monotonic()
        self.seconds, self.inside, self.beside_ms = {}, [], {}

    def _charge(self):
        now = time.monotonic()
        if self.inside:
            self.seconds[self.inside[-1]] += now - self.mark
        self.mark = now

    @contextlib.contextmanager
    def part(self, name):
        self._charge()
        self.inside.append(name)
        self.seconds.setdefault(name, 0)
        try:
            yield
        finally:
            self._charge()
            self.inside.pop()

    def beside(self, name, work, *args):
        """Run `work` in a thread other than the parts' own: its duration is kept apart from them, so their sum still never
        exceeds the whole."""
        started = time.monotonic()
        try:
            return work(*args)
        finally:
            self.beside_ms[name] = round((time.monotonic() - started) * 1000)

    def record(self):
        """Read once every thread given to `beside` has been joined."""
        found = dict(elapsed_ms=round((time.monotonic() - self.started) * 1000),
                     stage_ms={name: int(seconds * 1000) for name, seconds in self.seconds.items()})
        return dict(found, beside_ms=dict(self.beside_ms)) if self.beside_ms else found


# ---------------------------------------------------------------- Phase 4: configuration, secrets and certificates
# Local mirror of the server's runtime directory. Only MANAGED paths are sent; the CA key, CSRs and state stay here.
PRIVATE = RUNTIME/'private'
STATE = PRIVATE/'state.json'
SERVER_ROOT = '/opt/maps'
SERVER_RUNTIME = f'{SERVER_ROOT}/runtime'
SERVER_REPO = f'{SERVER_ROOT}/repo'
SERVICE_INPUTS = f'{SERVER_REPO}/deploy/service_inputs.py'
PULL = 'pull --quiet --policy missing'
# The national basemap archives (3 GB each) stay out of the managed trees (place() builds them in memory).
# national_basemap.py push puts each into its own folder here, named by its SHA-256, and never touches another one;
# Martin mounts the folder that the configuration names. So the old map serves until the restart, and stays the way back.
SERVER_BASEMAP = f'{SERVER_ROOT}/data/basemap'
# The national routing graph, postal boundaries and places (Phase 12) are kept out of the managed trees the same way;
# national_services.py push lays them out here and writes the verified SHA-256 list beside them.
SERVER_NATIONAL = national_services.DATA
SERVER_NATIONAL_MANIFEST = national_services.MANIFEST
# The national Nominatim database (Phase 12 H12a) is built in place by national_search.py and mounted read-write by the
# nominatim service only; the small sealed manifest beside it identifies the build, and its content restarts its readers.
SERVER_SEARCH = '/opt/maps/data/search'
SERVER_SEARCH_MANIFEST = national_services.SEARCH_MANIFEST_VM
SECRET_NAMES = ('store_password', 'database_password', 'relay_password', 'client_key_secret')
SECRET_ENV = {'MAPS_MARTIN_DSN', 'MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD', 'MAPS_GATEWAY_CLIENT_KEY_SECRET'}
# Exactly the files deploy/install-secrets.sh places for production (its /identity block serves only the local developer
# stand-in), plus the compose secret. Of these only java-adapter.json and identity-ca.pem leave this Mac.
SENT_PRIVATE = ('java-adapter.json', 'identity-ca.pem', 'edge-client.pem', 'edge-client-key.pem', 'relay-dsn', 'relay-aes-key',
                'edge-server.pem', 'edge-server-key.pem', 'gateway-ca.pem', 'database-ca.pem', 'security-journal-key',
                'gateway-client.p12', 'edge-ca.pem', 'database-server.pem', 'database-server-key.pem', 'database_password')
# The postgres user of deploy/Dockerfile.postgis (postgres:*-alpine). Postgres reads POSTGRES_PASSWORD_FILE after
# dropping to it; on Linux a root-only bind-mounted file is unreadable. deploy/install-secrets.sh and
# scripts/deploy/vault_secrets.sh use the same uid; tests/deploy/test_stack_configure.py reads it from the image source.
POSTGRES_UID = 70
PRIVATE_OWNER = {'database_password': (POSTGRES_UID, 0o400)}


def origin(config):
    return f"https://{config['public_hostname']}"


def identity(config):
    """The labouffe identity-maps listener the edge signs people in through (Phase 10), from the `identity` block. Its
    server CA is public and kept in the repository; a copy whose bytes differ from the recorded SHA-256 is refused before
    anything is rendered or sent."""
    settings = dict(config['identity'])
    url = urllib.parse.urlsplit(settings['url'])
    if url.scheme != 'https' or not url.hostname or not url.port or url.path or url.query or url.fragment or url.username:
        raise CheckFailed('identity_url_invalid')
    ca = (ROOT/settings['ca_file']).read_bytes()
    if hashlib.sha256(ca).hexdigest() != settings['ca_sha256']:
        raise CheckFailed('identity_ca_hash_differs')
    return dict(settings, ca=ca, host=url.hostname, port=url.port)


def adapter(state, config):
    settings = identity(config)
    return json.dumps({
        'identity': {'url': settings['url'], 'authority': settings['authority'], 'audience': settings['audience'],
                     'ca_file': '/run/maps/identity-ca.pem',
                     'certificate_file': '/run/maps/edge-client.pem', 'key_file': '/run/maps/edge-client-key.pem'},
        'public_origin': origin(config), 'base_path': '/', 'gateway_peer_uri': 'spiffe://maps.local/gateway',
        'relay_dsn_file': '/run/maps/relay-dsn', 'relay_key_file': '/run/maps/relay-aes-key', 'capacity': 10000,
        'listener': {'certificate_file': '/run/maps/edge-server.pem', 'key_file': '/run/maps/edge-server-key.pem',
                     'client_ca_file': '/run/maps/gateway-ca.pem'}}, indent=2)


def services_door(config):
    """Food Delivery's door for Maps, on the server of its sign-in listener."""
    port = config['services']['door_port']
    if type(port) is not int or not 1024 <= port <= 65535 or port == identity(config)['port']:
        raise CheckFailed('services_door_port_invalid')
    host = identity(config)['host']
    return f"https://{f'[{host}]' if ':' in host else host}:{port}"


def basemap_dir(config):
    return f"{SERVER_BASEMAP}/{config['map_data']['archive_sha256']}"


def environment(state, config, images):
    """compose.env: every non-secret variable the compose files require. MAPS_MARTIN_DSN carries the Martin role's
    Vault password, so vault_secrets.sh writes it into the VM-only secrets.env."""
    refs = dict(images)  # compose variable -> registry/maps/<name>:<tag>@<digest> (pins.compose_images)
    values = dict(
        MAPS_REPO_ROOT=SERVER_REPO, MAPS_RUNTIME_DIR=SERVER_RUNTIME, MAPS_BASEMAP_DIR=basemap_dir(config), MAPS_NATIONAL_DIR=SERVER_NATIONAL,
        MAPS_SEARCH_DIR=SERVER_SEARCH,
        MAPS_PUBLIC_HOST=config['public_hostname'], MAPS_PUBLIC_ORIGIN=origin(config),
        MAPS_PROXY_HTTPS_BIND='0.0.0.0:443', MAPS_PROXY_HTTP_BIND='0.0.0.0:80',
        MAPS_CLOUDFLARE_RANGES=' '.join(cloudflare_ranges.pinned(config)),
        MAPS_PRIVATE_AREAS_CONFIG=AREAS_CONFIG,
        MAPS_SERVICES_DOOR_URL=services_door(config),
        **refs)
    return ''.join(f'{key}={value}\n' for key, value in values.items())


def required_variables():
    """Every ${NAME...} the production compose files use, by a JSON walk (not grep): NAME -> required (has :?)."""
    import re
    found = {}

    def walk(value):
        if isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)
        elif isinstance(value, str):
            for name, rest in re.findall(r'\$\{([A-Z0-9_]+)(:?[?-][^}]*)?\}', value):
                found[name] = found.get(name, False) or rest.startswith(':?')
    for name in operate.COMPOSE_FILES:
        walk(json.loads((ROOT/'deploy'/name).read_text()))
    for name in re.findall(r'\{\$([A-Z0-9_]+)\}', (ROOT/'deploy/Caddyfile.cloudflare').read_text()):
        found[name] = True
    return found


def web_inputs():
    if git(ROOT, 'status', '--porcelain', '--', 'apps/web'):
        raise CheckFailed('web_source_dirty')
    return sha256_text(git(ROOT, 'ls-tree', '-r', 'HEAD', '--', 'apps/web'))


def page_map_files():
    """The files the page requires of a map bundle: REQUIRED_ASSETS in apps/web/src/map-assets/load.ts."""
    text = (ROOT/'apps/web/src/map-assets/load.ts').read_text()
    return set(re.findall(r'"([^"]+)"', re.search(r'REQUIRED_ASSETS[^=]*= \[(.*?)\];', text, re.S).group(1)))


def map_data(config, fixtures=None):
    """Prepare the map-data fixtures in RUNTIME for the public origin. Admission (synthetic and not production-admitted)
    is checked on the source bytes before anything is copied or sent. The default source is the retained owned fixture
    set named in the configuration, and its manifest hashes must match the pinned ones."""
    settings = config['map_data']
    source = Path(fixtures or settings['fixtures'])
    prepared = stack_build.prepare(source, RUNTIME, origin(config))
    if not fixtures:
        bundle = stack_build.sha256((source/stack_build.BUNDLE).read_bytes())
        if prepared['snapshot_sha256'] != settings['snapshot_manifest_sha256'] or bundle != settings['bundle_manifest_sha256']:
            raise CheckFailed('map_data_fixture_hash_differs')
        # The tile server reads the folder of this hash; another one would serve one map under the other's address.
        if json.loads((source/stack_build.SNAPSHOT).read_bytes()).get('archive_sha256') != settings['archive_sha256']:
            raise CheckFailed('map_data_archive_differs_from_snapshot')
        # The page refuses a bundle with any other list of files, and then shows no map (23 Dec 2026: seven new fonts were
        # merged while the configuration still named the bundle without them). national_basemap.py prepare --pin makes it.
        if set(json.loads((source/stack_build.BUNDLE).read_bytes()).get('files') or {}) != page_map_files():
            raise CheckFailed('map_data_bundle_differs_from_page')
    return prepared


def web_key(config):
    """What the web build is made from: apps/web's committed tree, the prepared fixtures and the origin."""
    return sha256_text(web_inputs() + stack_build.tree_digest(RUNTIME/'public-maps', RUNTIME/'map-assets') + origin(config))


def build_web(config):
    """Reuse the web build while what it is made from is unchanged."""
    key = web_key(config)
    marker = RUNTIME/'web.inputs'
    if (RUNTIME/'web/index.html').is_file() and marker.is_file() and marker.read_text().strip() == key:
        return False
    lis.web(origin(config))
    marker.write_text(key + '\n')
    return True


def release_config(config):
    """The national release service's production configuration (internal/releasestartup), for the files that
    national_services.py prepare pinned and push verified, served beside the prepared basemap asset release."""
    shipment = json.loads((national_services.OUT/'shipment.json').read_text())
    if shipment['config_sha256'] != national_services.sha256_file(national_services.CONFIG):
        raise CheckFailed('national_shipment_stale')
    snapshot, bundle = (RUNTIME/stack_build.SNAPSHOT).read_bytes(), (RUNTIME/stack_build.BUNDLE).read_bytes()
    basemap = stack_build.release(origin(config), snapshot, bundle)[0]
    return json.dumps(national_services.release_config(shipment, national_services.load_config(), basemap), indent=2) + '\n'


def managed(config, state, images):
    """Server path -> non-secret bytes owned by configure. Vault and CA outputs are never included."""
    files = {
        f'{SERVER_REPO}/deploy/install-secrets.sh': ((ROOT/'deploy/install-secrets.sh').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.production.json': ((ROOT/'deploy/compose.production.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.cloudflare.json': ((ROOT/'deploy/compose.cloudflare.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/publicmaps/martin.national.yaml': ((ROOT/'deploy/publicmaps/martin.national.yaml').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/nominatim-serve.sh': ((ROOT/'deploy/nominatim-serve.sh').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/vault_secrets.sh': ((ROOT/'scripts/deploy/vault_secrets.sh').read_bytes(), 0, 0o755),
        SERVICE_INPUTS: ((ROOT/'scripts/deploy/service_inputs.py').read_bytes(), 0, 0o755),
        f'{SERVER_REPO}/deploy/internal_ca.sh': ((ROOT/'scripts/deploy/internal_ca.sh').read_bytes(), 0, 0o755),
        f'{SERVER_RUNTIME}/Caddyfile': ((ROOT/'deploy/Caddyfile.cloudflare').read_bytes(), 0, 0o644),
        f'{SERVER_RUNTIME}/compose.env': (environment(state, config, images).encode(), 0, 0o600),
        f'{SERVER_RUNTIME}/private/java-adapter.json': (adapter(state, config).encode(), 0, 0o600),
        # labouffe's identity server CA (public). install-secrets.sh copies it to the edge; internal_ca.sh never writes it.
        f'{SERVER_RUNTIME}/private/identity-ca.pem': (identity(config)['ca'], 0, 0o644),
    }
    files[f'{SERVER_RUNTIME}/release/config.json'] = (release_config(config).encode(), 0, 0o644)
    # The web build and the prepared map-data fixtures (read by the 65532 public/assets users and Martin, all read-only).
    for tree in ('web', 'public-maps', 'map-assets'):
        for file in sorted((RUNTIME/tree).rglob('*')):
            if file.is_file():
                files[f'{SERVER_RUNTIME}/{tree}/{file.relative_to(RUNTIME/tree)}'] = (file.read_bytes(), 0, 0o644)
    return files


# A container keeps the folder and the files it was started with, so configure touches only what differs. A service that
# mounts a swapped tree restarts with it, and never sees half of a new one. In the other trees files are replaced one by
# one: Caddy reads `web` live, and three files of `deploy` are each mounted by one service.
SWAPPED_TREES = (f'{SERVER_RUNTIME}/public-maps', f'{SERVER_RUNTIME}/map-assets', f'{SERVER_RUNTIME}/release')
WEB = f'{SERVER_RUNTIME}/web'
IN_PLACE_TREES = (f'{SERVER_REPO}/deploy', WEB)
MANAGED_TREES = IN_PLACE_TREES + SWAPPED_TREES
MANAGED_FILES = (f'{SERVER_RUNTIME}/Caddyfile', f'{SERVER_RUNTIME}/compose.env', f'{SERVER_RUNTIME}/private/java-adapter.json',
                 f'{SERVER_RUNTIME}/private/identity-ca.pem')

LISTING = r"""set -u
for t in "$@"; do
  if [ -d "$t" ]; then find "$t" -type f -print0 | xargs -0 -r stat -c '%n %u %a' | while read -r n u a; do echo "$n $u $a $(sha256sum < "$n" | cut -c1-64)"; done
  elif [ -f "$t" ]; then echo "$t $(stat -c '%u %a' "$t") $(sha256sum < "$t" | cut -c1-64)"; fi
done"""


def remote_listing(target):
    script = f'set -- {" ".join(MANAGED_TREES + MANAGED_FILES)}\n{LISTING}\n'
    listing = {}
    for line in remote.run(target, script, 'stack_configure', 'listing', timeout=120, root=True).splitlines():
        path, owner, mode, digest = line.rsplit(' ', 3)
        listing[path] = (int(owner), int(mode, 8), digest)
    return listing


def expected_listing(files):
    return {path: (owner, mode, hashlib.sha256(data).hexdigest()) for path, (data, owner, mode) in files.items()}


def differences(expected, actual):
    """Paths (never contents) that are missing, stale or different."""
    return sorted({p for p in expected if actual.get(p) != expected[p]} | {p for p in actual if p not in expected})


def place(target, files, differ):
    """Send what differs in one tar with exact owners and modes: a swapped tree whole, everything else file by file. New
    files go first, then the web app's index.html, which names them, and stale files are removed last."""
    import io
    import shlex
    import tarfile
    trees = [tree for tree in SWAPPED_TREES if any(path.startswith(tree + '/') for path in differ)]
    in_trees = {path for path in {*files, *differ} if path.startswith(tuple(f'{tree}/' for tree in trees))}
    single = sorted((path for path in differ if path in files and path not in in_trees),
                    key=lambda path: (path == f'{WEB}/index.html', path))
    stale = [path for path in differ if path not in files and path not in in_trees]
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w') as archive:
        for path in [*sorted(in_trees & set(files)), *single]:
            data, owner, mode = files[path]
            info = tarfile.TarInfo(path.lstrip('/'))
            info.size, info.uid, info.gid, info.mode, info.mtime = len(data), owner, owner, mode, 0
            archive.addfile(info, io.BytesIO(data))
    script = f"""set -euo pipefail
stage="$(mktemp -d {SERVER_ROOT}/.stage-XXXXXX)"; chmod 0700 "$stage"; trap 'rm -rf "$stage"' EXIT
tar -x --same-owner --numeric-owner -p -C "$stage" -f -
for t in {' '.join(trees)}; do
  rm -rf "$t.new"; mkdir -p "$(dirname "$t")"
  if [ -d "$stage$t" ]; then mv "$stage$t" "$t.new"; else mkdir "$t.new"; fi
  chmod --reference="$t" "$t.new" 2>/dev/null || true
  rm -rf "$t.old"; [ -e "$t" ] && mv "$t" "$t.old"; mv "$t.new" "$t"; rm -rf "$t.old"
done
for f in {shlex.join(single)}; do mkdir -p "$(dirname "$f")"; mv -f "$stage$f" "$f"; done
for f in {shlex.join(stale)}; do rm -f "$f"; done
for t in {' '.join(IN_PLACE_TREES)}; do [ ! -d "$t" ] || find "$t" -mindepth 1 -type d -empty -delete; done
chmod 0700 {SERVER_RUNTIME}/private
"""
    subprocess_input = buffer.getvalue()
    run_id, started = remote.secrets.token_hex(8), time.monotonic()
    result = subprocess.run([*remote.ssh_argv(target), 'sudo -n bash -c ' + __import__('shlex').quote(script)], input=subprocess_input,
                            capture_output=True, timeout=300)
    if result.returncode:
        remote.log('stack_configure', 'place', run_id, started, 'ssh_unavailable' if result.returncode == 255 else 'remote_failed')
        raise remote.RemoteError('place_failed')
    remote.log('stack_configure', 'place', run_id, started)
    return len(subprocess_input)


def configure_checks(config, target, images):
    files = managed(config, None, images)
    actual = remote_listing(target)
    differ = differences(expected_listing(files), actual)
    env = dict(line.split('=', 1) for line in files[f'{SERVER_RUNTIME}/compose.env'][0].decode().splitlines())
    required = required_variables()
    results = {
        'server_matches': not differ,
        'compose_variables': all(env.get(name) for name, needed in required.items()
                                 if needed and name not in SECRET_ENV) and not set(env) - set(required),
        'private_dir_mode': stat_mode(target, f'{SERVER_RUNTIME}/private') == '700:0',
        'caddyfile_identical': files[f'{SERVER_RUNTIME}/Caddyfile'][0] == (ROOT/'deploy/Caddyfile.cloudflare').read_bytes(),
        'engine_replicas_derived': national_services.engine_replicas_declared() == national_services.engine_replicas(),
    }
    return results, differ


def stat_mode(target, path):
    return remote.run(target, f'stat -c %a:%u {path}', 'stack_configure', 'stat', root=True).strip()


def configure(config, target, images, fixtures=None, timings=None):
    timings = timings or Timings()
    prepared = map_data(config, fixtures)
    with timings.part('web_build'):
        rebuilt = build_web(config)
    files = managed(config, None, images)
    differ = differences(expected_listing(files), remote_listing(target))
    sent = place(target, files, differ) if differ else 0
    return dict(web_rebuilt=rebuilt, paths_changed=len(differ), changed_paths=differ, bytes_sent=sent, map_release=prepared['release'],
                snapshot_sha256=prepared['snapshot_sha256'])


# ---------------------------------------------------------------- Phase 5: rollout, access and verification
PROJECT = 'maps-staging'
COMPOSE = (f'docker compose --project-name {PROJECT} --env-file {SERVER_RUNTIME}/compose.env '
           f'--env-file {SERVER_RUNTIME}/private/secrets.env '
           + ''.join(f'-f {SERVER_REPO}/deploy/{name} ' for name in operate.COMPOSE_FILES) + '--profile map-data')
TOOLS = f'{SERVER_RUNTIME}/tools'
CLOSED_PATHS = ('/healthz', '/readyz', '/metrics', '/actuator', '/actuator/health', '/maps-service/x')
SERVER_PORTS = (80, 443, 5432, 6379, 8080, 8081, 8443, 8446, 8780, 9443)


# Written on the server by service_inputs.py before each start: the label that puts a service's mounted files, its secrets
# and the containers it follows into its compose config hash. Compose itself then restarts exactly what changed.
INPUTS_OVERRIDE = f'{SERVER_RUNTIME}/compose.inputs.json'


SEARCH_FILES = '/tmp/search-files'  # deploy/nominatim-serve.sh writes it: waiting, loading, then finished or failed
# Seconds. With a cold disk (25 December 2026) search first waits for the release service, 300 s at most, and then reads
# 11.8 GB at 49 MB/s, 243 s. After a deploy part of it is still in memory: 86 to 103 s on 24 December.
SEARCH_WAIT = 600
# search_load [state] waits until search has read its files into memory, or is in `state`, SEARCH_WAIT at most, and says
# how that ended.
SEARCH_LOAD = r"""search_load() {
  local id from=$SECONDS state
  id=$(__COMPOSE__ ps -q nominatim)
  while state=$(docker exec "$id" cat __FILES__ 2>/dev/null) || state=absent
    [ "$state" != "${1:-}" ] && case "$state" in waiting|loading|absent) [ $((SECONDS - from)) -lt __WAIT__ ] ;; *) false ;; esac; do sleep 2; done
  echo "$state"
}"""


def search_load():
    return SEARCH_LOAD.replace('__COMPOSE__', COMPOSE).replace('__FILES__', SEARCH_FILES).replace('__WAIT__', str(SEARCH_WAIT))


UP_SCRIPT = r"""set -euo pipefail
# One rollout at a time on the VM. On 3 Dec 2026 a failed `up` left containers created a minute before its own database
# step, consistent with two overlapping runs; a second run now fails at once with a named cause instead.
exec 9>__RUNTIME__/.up.lock
flock -n 9 || { echo rollout_in_progress >&2; exit 3; }
# No replica policy runs on the VM: Valhalla is one replica by its compose definition (see RETIRED_UNIT). A unit left by an
# earlier deploy is stopped and removed before any container changes, so it cannot scale against this rollout.
if [ -e /etc/systemd/system/__RETIRED_UNIT__ ]; then
  systemctl disable --now --quiet __RETIRED_UNIT__
  rm -f /etc/systemd/system/__RETIRED_UNIT__
  systemctl daemon-reload
fi
C="__COMPOSE__"
# Compose's own up output (never the psql steps, whose errors can echo a password) is kept for the failure diagnostics.
: > __RUNTIME__/up-compose.log
# start <seconds> <service>...: Compose recreates those whose image, definition, mounted files or followed containers
# changed, starts those that are down and leaves the rest alone. The labels are written anew each time, because they name
# the containers that the starts before this one may have replaced.
start() {
  seconds=$1; shift
  python3 __SERVICE_INPUTS__ label __INPUTS_OVERRIDE__ $C
  $C -f __INPUTS_OVERRIDE__ up --detach --pull never --wait --wait-timeout "$seconds" --no-deps "$@" 2>>__RUNTIME__/up-compose.log </dev/null
}
__SEARCH_LOAD__
containers() { docker ps -a --no-trunc --filter label=com.docker.compose.project=__PROJECT__ --format '{{.Label "com.docker.compose.service"}} {{.ID}}' | sort; }
before=$(containers)
# Vault values are interpolated into SQL literals below; refuse anything but the 64-hex form vault_secrets.sh generates.
hex64() { case "$1" in *[!0-9a-f]*|'') return 1 ;; esac; [ "${#1}" -eq 64 ]; }
# Every image comes from OCIR by digest (Phase 6); nothing is built or loaded here. maps-db comes out of the pinned tools
# image instead of being built on a laptop. Only an image the server lacks is asked of the registry: a digest never changes,
# and the registry's clean-up deletes earlier images that the server keeps for a rollback.
$C __PULL__
# Martin mounts the national archive read-only; without it Martin and then public fail with errors that do not say why.
basemap=$(sed -n 's/^MAPS_BASEMAP_DIR=//p' __RUNTIME__/compose.env)
[ -n "$basemap" ] && [ -s "$basemap/basemap.mbtiles" ] || { echo basemap_archive_missing >&2; exit 4; }
# Valhalla and the release service mount the national data read-only; national_services.py push puts it there.
[ -s __NATIONAL_MANIFEST__ ] || { echo national_data_missing >&2; exit 5; }
# The nominatim service serves the sealed national search build; national_search.py seal writes this manifest.
[ -s __SEARCH_MANIFEST__ ] || { echo national_search_missing >&2; exit 6; }
docker image inspect '__TOOLS_IMAGE__' >/dev/null 2>&1 || docker pull --quiet '__TOOLS_IMAGE__' >/dev/null
rm -f __TOOLS__/applied
tool=$(docker create '__TOOLS_IMAGE__')
install -d -m 0700 __TOOLS__
docker cp "$tool:/maps-db" __TOOLS__/maps-db.tmp && docker rm "$tool" >/dev/null
chmod 0700 __TOOLS__/maps-db.tmp && mv __TOOLS__/maps-db.tmp __TOOLS__/maps-db
# secrets-init copies the private files into the services' volumes and exits. It runs first on every rollout, so that the
# labels below describe what the services will read. (`up --wait` counts a container that has exited as a failure.)
python3 __SERVICE_INPUTS__ label __INPUTS_OVERRIDE__ $C
$C -f __INPUTS_OVERRIDE__ up --detach --pull never --no-deps secrets-init 2>>__RUNTIME__/up-compose.log </dev/null
installed=$(docker wait "$($C ps -aq secrets-init)")
[ "$installed" = 0 ] || { echo "secrets_install_failed:$installed" >&2; exit 7; }
start 240 database
# POSTGRES_PASSWORD_FILE applies only when the volume is first initialised; a password rotated in Vault is applied to
# the existing volume here, over the container's local socket, before anything authenticates with it.
database_password=$(cat __RUNTIME__/private/database_password)
hex64 "$database_password" || { echo bad_secret_format:database_password >&2; exit 1; }
$C exec -T database psql -X -q -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps >/dev/null <<SQL
ALTER ROLE maps_bootstrap PASSWORD '$database_password';
SQL
operator="postgres://maps_bootstrap:$database_password@127.0.0.1:5432/maps?sslmode=disable"
unset database_password
printf '%s' "$operator" | $C exec -T database sh -c 'umask 077; cat > /tmp/operator-dsn'
unset operator
# The database container is read-only, which `docker cp` refuses even for its /tmp.
$C exec -T database sh -c 'umask 077; cat > /tmp/maps-db && chmod 0700 /tmp/maps-db' < __TOOLS__/maps-db
trap '$C exec -T database rm -f /tmp/maps-db /tmp/operator-dsn >/dev/null 2>&1 || true' EXIT
for action in bootstrap migrate; do $C exec -T database /tmp/maps-db --dsn-file /tmp/operator-dsn --local-insecure $action >/dev/null; done
relay=$(cat __RUNTIME__/private/relay_password)
hex64 "$relay" || { echo bad_secret_format:relay_password >&2; exit 1; }
$C exec -T database psql -X -q -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps >/dev/null <<SQL
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'relay_runtime') THEN
    CREATE ROLE relay_runtime LOGIN NOINHERIT;
  END IF;
END \$\$;
ALTER ROLE relay_runtime PASSWORD '$relay';
GRANT maps_relay TO relay_runtime;
GRANT CONNECT ON DATABASE maps TO relay_runtime;
SQL
unset relay
# The edge's signed-in areas connect as areas_runtime, which can only become maps_spatial (internal/privateareas sets
# role=maps_spatial on every connection). Its password is the Vault value vault_secrets.sh writes into areas-dsn.
areas=$(cat __RUNTIME__/private/areas_password)
hex64 "$areas" || { echo bad_secret_format:areas_password >&2; exit 1; }
$C exec -T database psql -X -q -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps >/dev/null <<SQL
SET log_statement = 'none';
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'areas_runtime') THEN
    CREATE ROLE areas_runtime LOGIN NOINHERIT;
  END IF;
END \$\$;
ALTER ROLE areas_runtime PASSWORD '$areas';
GRANT maps_spatial TO areas_runtime;
GRANT CONNECT ON DATABASE maps TO areas_runtime;
SQL
unset areas
# Martin reads only the public fixture function, through its own login role (Vault password, see vault_secrets.sh).
martin=$(cat __RUNTIME__/private/martin_password)
hex64 "$martin" || { echo bad_secret_format:martin_password >&2; exit 1; }
$C exec -T database psql -X -q -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps >/dev/null <<SQL
SET log_statement = 'none';
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'martin_runtime') THEN
    CREATE ROLE martin_runtime LOGIN NOINHERIT;
  END IF;
END \$\$;
ALTER ROLE martin_runtime PASSWORD '$martin';
GRANT maps_martin TO martin_runtime;
GRANT CONNECT ON DATABASE maps TO martin_runtime;
GRANT USAGE ON SCHEMA tiles_public TO martin_runtime;
GRANT EXECUTE ON FUNCTION tiles_public.public_fixture(integer,integer,integer,json) TO martin_runtime;
SQL
unset martin
# Bootstrap, migrations and every grant above are applied: this names the tools image they came from. A pin of `tools`
# alone changes no service, and without this a deploy that only adds a migration would find nothing to do.
printf '%s\n' '__TOOLS_IMAGE__' > __TOOLS__/applied
# Martin waits for the database and `public` waits for Martin's health. Recreating Martin inside the final `up` failed
# twice on 3 Dec ("dependency martin failed to start ... No such container"), and an isolated probe of the same shape did
# not reproduce it (cause unknown). Martin is started on its own, before anything that waits on it.
start 240 martin
# Everything not started above, each service after the ones it calls.
waves=$(python3 __SERVICE_INPUTS__ waves '__STARTED__' $C)
# What follows search (release, edge, gateway, proxy) waits until search has read its files: on 24 Dec 2026 that reading
# kept the disk so busy that the new gateway stood still for 61 s with the old one already gone. The old ones serve until
# then. However the load ends, the start goes on; the deploy's own check (search_loaded) judges it. Search itself waits when no
# release service serves (deploy/nominatim-serve.sh): then the start goes on at once, or each would wait for the other.
while read -r wave; do
  start 300 $wave
  case " $wave " in *' nominatim '*) echo "search_files=$(search_load waiting </dev/null)" ;; esac
done <<<"$waves"
# Boot order (see BOOT_UNIT). Installed and activated while this run holds the lock, so the unit's own start finds the
# lock taken and returns at once; it only marks the unit active so that shutdown runs its ordered stop.
unit=/etc/systemd/system/__BOOT_NAME__
if ! echo __BOOT_UNIT_B64__ | base64 -d | cmp -s - "$unit"; then
  echo __BOOT_UNIT_B64__ | base64 -d > "$unit.tmp" && chmod 0644 "$unit.tmp" && mv "$unit.tmp" "$unit"
  systemctl daemon-reload
fi
systemctl enable --quiet __BOOT_NAME__
systemctl is-active --quiet __BOOT_NAME__ || systemctl start __BOOT_NAME__
echo "recreated=$(comm -13 <(echo "$before") <(containers) | cut -d' ' -f1 | sort -u | paste -sd' ')"
"""
BOOT_NAME = 'maps-stack.service'
# After a reboot the Docker daemon restarts every `unless-stopped` container at once and ignores compose depends_on:
# on 3 Dec 2026 (reboot-check 20261203T050311Z) maps-public refused to start 5 times before Martin answered and edge
# restarted twice. This unit stops the stack with compose on shutdown, which marks each container stopped so the daemon
# leaves it down at boot, and then starts it with compose, which waits for every depends_on condition. Restart policies
# still recover a crash at runtime. Wants (not Requires) docker: with live-restore, a daemon restart must not stop the
# stack. The start takes the rollout lock without waiting (-E 0): a deploy holding it is already bringing the stack up.
# It starts twice: first the page and sign-in (BOOT_FIRST, and through depends_on what they need), then the rest. Search reads
# 11.8 GB as it starts, and a gateway that started beside that stood still for 61 s (24 Dec 2026, CP-163). Search lets the release
# service read its own files first, so directions and PIN codes do not wait for that (deploy/nominatim-serve.sh). The second start
# follows also when the first fails, names no service, and decides how the unit ends.
BOOT_FIRST = ('proxy', 'public', 'assets')
BOOT_START = f'{COMPOSE} up --detach --no-recreate --pull never --wait --wait-timeout'
BOOT_UNIT = f"""[Unit]
Description=Maps stack (compose project {PROJECT}) in dependency order
Wants=docker.service network-online.target
After=docker.service network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/flock -n -E 0 {SERVER_RUNTIME}/.up.lock /usr/bin/sh -c '{BOOT_START} 240 {" ".join(BOOT_FIRST)}; {BOOT_START} 600'
ExecStop=/usr/bin/sh -c '{COMPOSE} stop --timeout 30'
TimeoutStartSec=900
TimeoutStopSec=600

[Install]
WantedBy=multi-user.target
"""
# The replica policy unit earlier deploys installed (21 Dec 2026: removed with the policy). Valhalla runs one replica
# because the release service sends it at most CountryEngineSlots operations at once, as many as one replica's worker
# threads, so a second adds no capacity (tests/deploy/test_national_services.py, ValhallaEngine).
RETIRED_UNIT = 'maps-autoscale.service'
BOOT_CHECK = (f'systemctl is-enabled {BOOT_NAME}; systemctl is-active {BOOT_NAME}; '
              f'[ -e /etc/systemd/system/{RETIRED_UNIT} ] && echo retired-unit-present || echo retired-unit-absent; '
              f'sha256sum /etc/systemd/system/{BOOT_NAME} | cut -d" " -f1; true')


def boot_checks(text):
    """The boot unit is enabled and active (active means its ordered stop runs at shutdown), its file is the one this checkout
    writes, and no replica policy unit is left."""
    lines = text.split()
    return {'boot_unit': lines[:2] == ['enabled', 'active'], 'no_replica_policy_unit': lines[2:3] == ['retired-unit-absent'],
            'boot_unit_current': lines[3:4] == [sha256_text(BOOT_UNIT)]}
# Started, in order, before the waves; the waves start exactly the rest.
STARTED_FIRST = ('database', 'secrets-init', 'martin')


def up_script(tools_image):
    """Database first; bootstrap and migrate (both idempotent, so every deploy applies new migrations); the relay login
    reads its Vault-managed password on the VM; then every service waits for health. Secrets never enter process argv."""
    script = UP_SCRIPT
    for name, value in dict(SEARCH_LOAD=search_load(), COMPOSE=COMPOSE, TOOLS=TOOLS, RUNTIME=SERVER_RUNTIME,
                            PROJECT=PROJECT,
                            NATIONAL_MANIFEST=SERVER_NATIONAL_MANIFEST, SEARCH_MANIFEST=SERVER_SEARCH_MANIFEST,
                            SERVICE_INPUTS=SERVICE_INPUTS, INPUTS_OVERRIDE=INPUTS_OVERRIDE, PULL=PULL, TOOLS_IMAGE=tools_image,
                            STARTED='|'.join(STARTED_FIRST), BOOT_UNIT_B64=base64.b64encode(BOOT_UNIT.encode()).decode(),
                            BOOT_NAME=BOOT_NAME, RETIRED_UNIT=RETIRED_UNIT).items():
        script = script.replace(f'__{name}__', value)
    return script


def diagnostics(target, label):
    """First-failure evidence: container states and bounded log tails. Stays in gitignored evidence/."""
    out = ROOT/'evidence/deploy/oracle-staging/stack'/f'{stamp()}-{label}'
    out.mkdir(parents=True, exist_ok=True)
    try:
        text = remote.run(target, f'{COMPOSE} ps -a --format json; for s in $({COMPOSE} config --services); do '
                                  f'echo "=== $s"; {COMPOSE} logs --no-color --tail 80 "$s" 2>&1; done; '
                                  f'echo "=== compose up"; tail -n 60 {SERVER_RUNTIME}/up-compose.log', 'stack_up', 'diagnostics',
                          timeout=120, root=True)
    except remote.RemoteError as failure:
        text = f'diagnostics unavailable: {failure.kind}'
    (out/'diagnostics.txt').write_text(text)
    return out.relative_to(ROOT)


AREA_COVERAGE = ROOT/'config/deploy/area-coverage.json'  # scripts/deploy/area_coverage.py build writes it
AREAS_CONFIG = '/run/maps/areas-config.json'  # the edge's path; vault_secrets.sh writes it, install-secrets.sh places it
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')


def area_coverage():
    """The coverage release and source kind the edge's areas config names (shell-safe by construction)."""
    document = json.loads(AREA_COVERAGE.read_text())
    if not UUID.match(document.get('release_id', '')) or document.get('source_kind') not in ('synthetic', 'admitted'):
        raise CheckFailed('area_coverage_manifest_invalid')
    return document


secrets_passes = []  # one entry per pass that reached the VM; a deploy's receipt counts its own


def vault_environment(target):
    """The exports vault_secrets.sh reads; refused before anything is sent."""
    identifiers = {name: target.get(name) for name in ('maps_vault_ocid', 'maps_compartment_ocid', 'maps_key_ocid')}
    if not all(identifiers.values()):
        raise CheckFailed('vault_identifiers_missing')
    coverage = area_coverage()
    return f'''export MAPS_VAULT_OCID={identifiers['maps_vault_ocid']}
export MAPS_COMPARTMENT_OCID={identifiers['maps_compartment_ocid']}
export MAPS_KEY_OCID={identifiers['maps_key_ocid']}
export MAPS_AREAS_COVERAGE_RELEASE={coverage['release_id']}
export MAPS_AREAS_COVERAGE_KIND={coverage['source_kind']}'''


def secrets_step(target, stage, body):
    """One part of a secrets pass, as its own remote call; `body` ends by printing secrets_ok or `failed: <names>`."""
    script = f'''set -euo pipefail
# Any other failing step names its line and exit code instead of a bare remote_failed (4 Dec 2026: the second fetch
# of a deploy failed twice in a row while the same script passed on its own, with no cause left to read).
trap 'echo "failed: secrets_line_${{LINENO}}_rc_$?"; exit 0' ERR
{body}
'''
    result = remote.run(target, script, 'stack_secrets', stage, timeout=300, root=True, retain_stderr=False)
    if 'secrets_ok' not in result.splitlines():
        # Only file names and counts are printed; never a value.
        raise CheckFailed(' '.join(line for line in result.splitlines() if line.startswith('failed:')) or 'secrets_unconfirmed')
    return result


def secrets_vault(target):
    """Fetch the Vault values into the VM's private directory."""
    exports = vault_environment(target)
    secrets_passes.append(None)
    # remote.run keeps no stderr, so each step names itself and its exit code on failure (3 Dec 2026: a bare
    # remote_failed at this stage cleared on rerun with no cause left to read).
    secrets_step(target, 'vault', f'''{exports}
rc=0; {SERVER_REPO}/deploy/vault_secrets.sh {SERVER_RUNTIME}/private || rc=$?
[ "$rc" = 0 ] || {{ echo "failed: vault_fetch_rc_$rc"; exit 0; }}
echo secrets_ok''')


def secrets_certificates(config, target, check=False):
    """Maintain the VM-local certificates (not with `check`), then check every private file's mode and owner."""
    renew = '' if check else f'''rc=0
{SERVER_REPO}/deploy/internal_ca.sh {SERVER_RUNTIME}/private {config['certificate_days']} {config['certificate_renew_days']} {config['certificate_ca_days']} || rc=$?
[ "$rc" = 0 ] || {{ echo "failed: internal_ca_rc_$rc"; exit 0; }}
'''
    secrets_step(target, 'certificates', f'''{renew}bad=""
for file in store_password relay_password client_key_secret martin_password areas_password relay-aes-key security-journal-key relay-dsn areas-dsn areas-config.json secrets.env; do
  [ -s {SERVER_RUNTIME}/private/$file ] && [ "$(stat -c %a:%u {SERVER_RUNTIME}/private/$file)" = 600:0 ] || bad="$bad bad_secret:$file"
done
[ -s {SERVER_RUNTIME}/private/database_password ] && [ "$(stat -c %a:%u {SERVER_RUNTIME}/private/database_password)" = 400:{POSTGRES_UID} ] || bad="$bad bad_secret:database_password"
[ "$(stat -c %a:%u {SERVER_RUNTIME}/private/ca/key.pem)" = 400:0 ] || bad="$bad bad_secret:ca_key"
[ -z "$bad" ] && echo secrets_ok || echo "failed:$bad"''')


def ca_key_search(target):
    """The CA key exists exactly once on the VM's filesystem. Returns the count found, refusing any other than 1."""
    result = secrets_step(target, 'ca_key_search', f'''digest=$(sha256sum {SERVER_RUNTIME}/private/ca/key.pem | cut -d' ' -f1)
# A copy with the key's SHA-256 has exactly its byte size, so only files of that size are read and hashed.
bytes=$(stat -c %s {SERVER_RUNTIME}/private/ca/key.pem)
[ "${{bytes:-0}}" -gt 0 ] || {{ echo "failed: bad_secret:ca_key"; exit 0; }}
# find exits 1 when a file it listed is gone before it is hashed. During a deploy (configure replaces files) that
# failed this whole step under pipefail (4 Dec 2026, secrets_line_24_rc_1). The count is still exact for the files that
# exist, and a broken scan counts 0, so its exit status is not the result. Its error lines (paths only) are kept.
count=$( {{ find / -xdev -type f -size "${{bytes}}c" -exec sha256sum {{}} + 2>{SERVER_RUNTIME}/ca-scan-errors.log || true; }} | awk -v d="$digest" '$1 == d {{n++}} END {{print n+0}}')
echo "ca_key_copies=$count"
[ "$count" = 1 ] && echo secrets_ok || echo "failed: ca_key_not_unique:$count"''')
    return int(next(line for line in result.splitlines() if line.startswith('ca_key_copies=')).split('=', 1)[1])


def maintain_secrets(config, target, check=False):
    """One whole pass: Vault values, VM-local certificates and the CA key search; checks return only names and safe
    metadata. A deploy makes the same three calls itself, to run the search beside the image pull."""
    if check:
        vault_environment(target)
    else:
        secrets_vault(target)
    secrets_certificates(config, target, check)
    ca_key_search(target)
    if check and any('PRIVATE KEY-----' in path.read_text(errors='ignore') for path in RUNTIME.rglob('*') if path.is_file()):
        raise CheckFailed('mac_private_keys_remain')
    return 'secrets_ok'


def tools_image():
    found, failures = pins.load()
    if failures:
        raise CheckFailed('; '.join(failures))
    return pins.reference('tools', found['tools'])


def deliver_national(target):
    """Changed routing, postal or type-ahead files reach the VM here and not earlier: from the moment a pinned file is replaced,
    the running release service refuses its graph until `up` restarts it. A new one refuses to start without them."""
    try:
        return national_services.deliver(target)
    except national_services.Refused as refusal:
        raise CheckFailed(f'national_files: {refusal}') from None


def up(config, target, images):
    """Start the pinned images. It makes no secrets pass: the caller has just made one (run_deploy, the `up` action)."""
    try:
        output = remote.run(target, up_script(tools_image()), 'stack_up', 'compose_up', timeout=900 + SEARCH_WAIT, root=True,
                            retain_stderr=False)  # psql errors can echo a password; up-compose.log is the safe record
    except remote.RemoteError:
        print(f'diagnostics: {diagnostics(target, "up-failure")}', file=sys.stderr)
        raise
    ended = next((line for line in output.splitlines() if line.startswith('recreated=')), None)
    if ended is None:  # the script's last line: on 1 Dec it stopped half way and still exited 0
        raise CheckFailed('rollout_unconfirmed')
    return dict(recreated=ended.split('=', 1)[1].split())


def rollout_state(target):
    """What `up` would change, found without changing anything. Returns (checks, inputs): inputs:<service>, its containers
    run exactly the current definition, mounted files, secrets and followed containers; migrations_applied, the last
    rollout finished the pinned tools image's migrations. inputs is service -> dict(now, started)."""
    text = remote.run(target, f'set -e\npython3 {SERVICE_INPUTS} state {COMPOSE}\ncat {TOOLS}/applied 2>/dev/null || echo none',
                      'stack_deploy', 'service_inputs', root=True)
    state, applied = text.splitlines()
    state = json.loads(state)
    checks = {f'inputs:{name}': row['current'] for name, row in sorted(state.items())}
    checks['migrations_applied'] = applied == tools_image()
    return checks, {name: dict(now=row['inputs'], started=row['started']) for name, row in state.items()}


def restart_reasons(before, after):
    """service -> the inputs that differ between the label it ran with and the one it runs with now, for a deploy receipt."""
    found = {}
    for name, row in after.items():
        old, new = (before.get(name) or {}).get('started') or {}, row['started'] or {}
        changed = sorted(key for key in {*old, *new} if old.get(key) != new.get(key))
        if changed:
            found[name] = changed if old else ['no_label']
    return found


def mount_checks(target, files):
    """mounts:<service>: every read-only file its running container sees is the one deployed. On 1 December the server
    had the new java-adapter.json and the running edge the old one. Returns (checks, service -> differing paths)."""
    sent = {path: hashlib.sha256(data).hexdigest() for path, (data, _, _) in files.items()}
    script = f"python3 {SERVICE_INPUTS} mounts {COMPOSE} <<'SENT'\n{json.dumps(sent)}\nSENT\n"
    found = json.loads(remote.run(target, script, 'stack_deploy', 'mounted_files', root=True))
    checks = {f'mounts:{name}': found.get(name) == [] for name in sorted(expected_services() - {'secrets-init'})}
    return checks, {name: paths for name, paths in found.items() if paths}


STATUS_FORMAT = ('{{index .Config.Labels "com.docker.compose.service"}} {{.State.Status}} '
                 '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} {{.State.ExitCode}} {{.RestartCount}}')


IMAGE_FORMAT = '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}}'


def service_variables():
    """compose service -> the image variable it runs."""
    found = {}
    for name in operate.COMPOSE_FILES:
        for service, spec in json.loads((ROOT/'deploy'/name).read_text())['services'].items():
            match = re.match(r'\$\{(MAPS_[A-Z_]+_IMAGE)', spec.get('image') or '')
            if match:
                found[service] = match.group(1)
    return found


def running_images(target):
    """service -> dict(variable, digests, platform) for every container of the project."""
    script = (f"for id in $({COMPOSE} ps -a -q); do set -- $(docker inspect --format '{IMAGE_FORMAT}' $id); "
              "echo \"$1 $(docker image inspect --format '{{.Os}}/{{.Architecture}} {{json .RepoDigests}}' $2)\"; done")
    variables, found = service_variables(), {}
    for line in remote.run(target, script, 'stack_images', 'inspect', root=True).splitlines():
        service, platform, digests = line.split(' ', 2)
        found[service] = dict(variable=variables.get(service), platform=platform, digests=json.loads(digests))
    return found


def image_checks(found, pinned):
    """Healthy is not deployed: every container must run the exact pinned digest, natively on linux/arm64."""
    results = {}
    for service, item in sorted(found.items()):
        ref = pinned.get(item['variable'] or '')
        wanted = None
        if ref:
            named, digest = ref.split('@', 1)  # registry/maps/<name>:<tag>@sha256:...
            wanted = f"{named.rsplit(':', 1)[0]}@{digest}"
        results[f'image:{service}'] = bool(wanted) and wanted in item['digests'] and item['platform'] == 'linux/arm64'
    return results


def services(target):
    """service -> dict(state, health, exit_code, restarts, replicas) from docker inspect of the project's containers."""
    script = f"for id in $({COMPOSE} ps -a -q); do docker inspect --format '{STATUS_FORMAT}' $id; done"
    return parse_services(remote.run(target, script, 'stack_status', 'inspect', root=True))


def parse_services(text):
    found = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 5:
            name, status, health, code, restarts = parts
            seen = found.get(name)
            replicas = seen['replicas'] + 1 if seen else 1
            # A scaled service has one line per replica: an unhealthy one must not be hidden by a healthy one.
            if seen and (seen['state'] != 'running' or seen['health'] not in ('healthy', 'none') or seen['restarts']):
                seen['replicas'] = replicas
                continue
            found[name] = dict(state=status, health=health, exit_code=int(code), restarts=int(restarts), replicas=replicas)
    return found


def expected_services():
    """Every service of the compose files; production runs the map-data profile (Phase 9)."""
    names = set()
    for name in operate.COMPOSE_FILES:
        names |= set(json.loads((ROOT/'deploy'/name).read_text())['services'])
    return names


def search_loaded(target):
    """Wait until search has read its files into memory; returns (checks, detail). On 24 December 2026 the public checks
    ran meanwhile: the gateway, just started, took over the 2 s that the edge gives a TLS handshake, and three checks
    failed that passed minutes later. A failed load, or one that is not over in SEARCH_WAIT, fails the check."""
    state = remote.run(target, search_load() + '\nsearch_load', 'stack_search', 'files_loaded', timeout=SEARCH_WAIT + 60,
                       root=True).strip()
    return {'search_loaded': state == 'finished'}, {'search_files': state}


FEATURES = ('postal', 'routing', 'search')  # what the live site offers beyond the map; a ship asks for the same (ship.py)
FEATURE_WAIT = 600  # seconds; at the reboot of 25 December 2026 they were back 330 s after the last container started


def features_live(config):
    """Wait until the site itself says that every one of FEATURES is available; returns (checks, detail). The release
    service has no health check and opens its port only when it has read its files, so a container that runs says nothing:
    on 25 December 2026 reboot-check passed 85 s before directions, PIN codes and searches were back. The last answer counts."""
    request = urllib.request.Request(f"https://{config['public_hostname']}/api/v1/capabilities",
                                     headers={'User-Agent': 'maps-stack/1', 'Accept': 'application/json'})  # Cloudflare refuses urllib's own
    started, run_id = time.monotonic(), secrets.token_hex(8)
    while True:
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                said, kind = json.loads(response.read(1 << 20)), None
        except (OSError, ValueError, http.client.HTTPException) as failure:
            said, kind = None, type(failure).__name__
        found = said.get('features') if isinstance(said, dict) else None
        live = {name: isinstance(found, dict) and isinstance(found.get(name), dict) and found[name].get('available') is True
                for name in FEATURES}
        waited = time.monotonic() - started
        if all(live.values()) or waited >= FEATURE_WAIT:
            break
        time.sleep(5)
    remote.log('stack_verify', 'features_live', run_id, started, None if all(live.values()) else kind or 'feature_unavailable')
    return {f'feature:{name}': ok for name, ok in live.items()}, {'features_seconds': round(waited)}


def status_checks(found):
    results = {}
    for name in sorted(expected_services()):
        item = found.get(name)
        if name == 'secrets-init':
            results[f'service:{name}'] = bool(item) and item['state'] == 'exited' and item['exit_code'] == 0
        else:
            results[f'service:{name}'] = bool(item) and item['state'] == 'running' and item['health'] in ('healthy', 'none') \
                and item['restarts'] == 0
    results['no_unexpected_services'] = not set(found) - expected_services()
    results['engine_replicas'] = found.get('valhalla', {}).get('replicas') == national_services.engine_replicas()
    return results


def exposure(target, config):
    """Direct connections from this Mac must fail, and the only public bindings are the proxy's 80/443, which the OCI
    and host firewalls restrict to Cloudflare's ranges."""
    import socket

    def connects(port):
        try:
            with socket.create_connection((target['host'], port), timeout=4):
                return True
        except OSError:
            return False
    # Side by side: a port the firewalls drop costs the whole timeout, so one after another they took most of the check.
    with concurrent.futures.ThreadPoolExecutor(len(SERVER_PORTS)) as pool:
        opened = [port for port, answered in zip(SERVER_PORTS, pool.map(connects, SERVER_PORTS)) if answered]
    bindings = remote.run(target, 'docker ps --format "{{.Ports}}"', 'stack_verify', 'bindings', root=True)
    public = [b for b in bindings.replace(',', ' ').split() if '->' in b and not b.startswith(('127.0.0.1:', '[::1]:'))]
    allowed = [b for b in public if re.match(r'^(?:0\.0\.0\.0|\[::\]):(?:80|443)->', b)]
    ports = {re.match(r'^(?:0\.0\.0\.0|\[::\]):(80|443)->', b).group(1) for b in allowed}
    closed = not opened and len(allowed) == len(public) and ports == {'80', '443'}
    return closed, opened, public


PUBLIC_CHECKS = ('tls_edge', 'session', 'private_not_cached', 'unknown_api_404', 'web_index', 'web_assets', 'web_sign_in',
                 'app_sign_in', 'http_redirect', *(f'closed:{path}' for path in CLOSED_PATHS))
# Vite lists the files a script loads later in its __vite__mapDeps. The page loads in steps, so the entry names the shell's
# files and only those name the rest (captured from the live bundle, 23 Dec 2026).
LAZY_FILE = re.compile(rb'"assets/([A-Za-z0-9_.-]+\.(?:js|css))"')
LAZY_FILES_LIMIT = 60
# The sign-in of the page: it asks the app for a pass, and sends a person to the app's sign-in page (quiet-sign-in.ts).
SIGN_IN_PATHS = (b'https://labouffe.in', b'/api/v1/auth/maps-pass', b'/login?for=maps')
# labouffe's shared screens (@labouffe/ui): the reset scoped to their root attribute.
SIGN_IN_SCOPE = re.compile(rb'@scope\s*\(\[data-lb-ui\]\)')
# labouffe's typeface, bundled with Maps (@fontsource/plus-jakarta-sans): the Latin regular face the stylesheet links.
SIGN_IN_FONT = re.compile(rb'url\((/assets/plus-jakarta-sans-latin-400-normal-[A-Za-z0-9_-]+\.woff2)\)')


def sign_in_served(bundles, fetch):
    """web_sign_in: the served page signs in through the app, and loads labouffe's shared screens (@labouffe/ui, pinned in
    apps/web/labouffe-ui.pin.json) with the reset scoped to them and labouffe's typeface served from Maps itself. A deploy
    that serves an older page, a stale bundle, a missing chunk or a font that falls back to the page's HTML fails here by
    name."""
    scripts, styles, seen, unread = list(bundles), [], set(), list(bundles)
    while unread:
        for name in LAZY_FILE.findall(unread.pop()):
            if name in seen:
                continue
            seen.add(name)
            if len(seen) > LAZY_FILES_LIMIT:
                return False
            code, headers, body = fetch('/assets/' + name.decode())
            script = name.endswith(b'.js')
            if code != 200 or ('javascript' if script else 'text/css') not in (headers.get('Content-Type') or ''):
                return False
            (scripts if script else styles).append(body)
            if script:
                unread.append(body)
    if not any(all(path in script for path in SIGN_IN_PATHS) for script in scripts):
        return False
    font = next(filter(None, map(SIGN_IN_FONT.search, styles)), None)
    if font is None or not any(map(SIGN_IN_SCOPE.search, styles)):
        return False
    code, headers, face = fetch(font[1].decode())
    return code == 200 and 'font/woff2' in (headers.get('Content-Type') or '') and face.startswith(b'wOF2')
APP_HOST = 'labouffe.in'


def app_answers(maps_origin, challenge, context):
    """app_sign_in: the app tells the page of Maps whether somebody is signed in there, as the page asks it: from Maps' address
    and with the browser's cookies allowed. Nobody is signed in here, so no person, code or SMS is needed."""
    import http.client
    connection = http.client.HTTPSConnection(APP_HOST, 443, context=context, timeout=20)
    try:
        connection.request('POST', '/api/v1/auth/maps-pass', json.dumps({'challenge': challenge}).encode(),
                           {'Origin': maps_origin, 'Content-Type': 'application/json', 'User-Agent': 'maps-deploy-verify/1'})
        answer = connection.getresponse()
        body = json.loads(answer.read(1 << 16))
        return answer.status == 200 and body.get('data') == {'signedIn': False} \
            and answer.headers.get('Access-Control-Allow-Origin') == maps_origin \
            and answer.headers.get('Access-Control-Allow-Credentials') == 'true'
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        return False
    finally:
        connection.close()


ORIGIN_CERTIFICATE = r"""set -euo pipefail
served=$(printf '' | openssl s_client -connect 127.0.0.1:443 -servername __HOST__ 2>/dev/null | openssl x509)
printf '%s\n' "$served" | openssl x509 -noout -issuer -ext subjectAltName
printf '%s\n' "$served" | openssl x509 -noout -checkend 2592000 >/dev/null && echo lifetime=ok || echo lifetime=short
[ "$(printf '%s\n' "$served" | openssl x509 -noout -fingerprint -sha256)" = \
  "$(openssl x509 -in __RUNTIME__/private/origin.crt -noout -fingerprint -sha256)" ] && echo installed=served || echo installed=stale
"""


def origin_checks(text, host):
    """origin_strict: the certificate the proxy serves for the host is Cloudflare Origin CA, names exactly the host,
    has more than 30 days left and is the file installed by origin_certificate.py (a renewal the proxy has not picked
    up fails here)."""
    issuer = next((line for line in text.splitlines() if line.startswith('issuer=')), '')
    return ('cloudflare origin' in issuer.lower() and f'DNS:{host}' in origin_certificate.subject_names(text)
            and 'lifetime=ok' in text.splitlines() and 'installed=served' in text.splitlines())


WEB_CONNECTIONS = 4  # requests at once to the public hostname: far below the gateway's 100 a second per client


@contextlib.contextmanager
def web_reader(host, context, limit):
    """`get(path, headers=None)`: a future of (status, headers, body up to `limit`) over HTTPS, WEB_CONNECTIONS at a time,
    each worker on one kept connection. Leaving the block cancels what has not started, waits for what has and closes
    every connection. A GET is repeated once, on a new connection, only when a kept one turns out to be closed before any
    byte of the answer: a first use, a timeout, a status or a failure part way is the answer."""
    import http.client
    import ssl
    import threading
    local, opened = threading.local(), []
    closed_while_idle = (ConnectionResetError, BrokenPipeError, http.client.CannotSendRequest, ssl.SSLEOFError)

    class Response(http.client.HTTPResponse):
        def begin(self):
            local.heard = bool(self.fp.peek(1))
            super().begin()

    def read(path, headers):
        while True:
            connection, local.connection = getattr(local, 'connection', None), None
            reused = connection is not None
            if not reused:
                connection = http.client.HTTPSConnection(host, 443, context=context, timeout=20)
                connection.response_class = Response
                opened.append(connection)
            local.heard = False
            try:
                connection.request('GET', path, headers=headers)
                response = connection.getresponse()
                answer = response.status, response.headers, response.read(limit)
            except Exception as failure:
                connection.close()
                if reused and not local.heard and isinstance(failure, closed_while_idle):
                    continue
                raise
            if response.isclosed() and not response.will_close:  # an unread rest would answer the next request
                local.connection = connection
            else:
                connection.close()
            return answer

    pool = concurrent.futures.ThreadPoolExecutor(WEB_CONNECTIONS)
    try:
        yield lambda path, headers=None: pool.submit(read, path, headers or {})
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
        for connection in opened:
            connection.close()


def public_verify(config, target):
    """Verify through Cloudflare's public hostname, as a browser reaches it: the edge certificate (system trust), the
    anonymous session, caching, closed and unknown paths, the web app, the HTTP redirect, the origin certificate and the
    origin's closed ports, and that the app answers the page of Maps. Every failure is a named False, never a crash."""
    import http.client
    import ssl
    host = config['public_hostname']
    if not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,}', host):
        raise CheckFailed('public_hostname_invalid')
    context = ssl.create_default_context()
    results = {}
    started = time.monotonic()

    def redirect():
        connection = http.client.HTTPConnection(host, 80, timeout=20)
        try:
            connection.request('GET', '/')
            response = connection.getresponse()
            response.read(1 << 20)
            return response.status, response.headers
        finally:
            connection.close()

    def kind(headers):
        return headers.get('Content-Type') or ''

    stage = 'public_requests'
    try:
        # Requests go out side by side; their results are judged in one fixed order, so a failed request leaves the same
        # checks unmade whatever finished first.
        with web_reader(host, context, 1 << 20) as get:
            first = get('/api/v1/maps-session/session')
            closed = {path: get(path) for path in CLOSED_PATHS}
            unknown, index = get('/api/does-not-exist'), get('/')
            status, headers, body = first.result()
            results['tls_edge'] = status == 200
            session = json.loads(body) if status == 200 else {}
            results['session'] = status == 200 and 'application/json' in kind(headers) and session.get('available') is True \
                and session.get('authenticated') is False
            _, second, _ = get('/api/v1/maps-session/session').result()  # after the first answer: it tests caching
            results['private_not_cached'] = all((h.get('CF-Cache-Status') or '').upper() in ('BYPASS', 'DYNAMIC')
                                                for h in (headers, second))
            for path, answer in closed.items():
                code, headers, _ = answer.result()
                results[f'closed:{path}'] = code == 404 and 'text/html' not in kind(headers)
            code, headers, _ = unknown.result()
            results['unknown_api_404'] = code == 404 and 'text/html' not in kind(headers)
            code, headers, page = index.result()
            results['web_index'] = code == 200 and 'text/html' in kind(headers)
            assets = sorted(set(re.findall(rb'(?:src|href)="(/assets/[^"]+)"', page)))
            mime = {'.js': 'javascript', '.css': 'text/css'}
            fetched = [(asset, get(asset.decode())) for asset in assets]
            results['web_assets'] = bool(assets)
            bundles = []
            for asset, answer in fetched:
                code, headers, body = answer.result()
                expected = mime.get(Path(asset.decode()).suffix)
                results['web_assets'] = results['web_assets'] and code == 200 and (expected is None or expected in kind(headers))
                if asset.endswith(b'.js'):
                    bundles.append(body)
            results['web_sign_in'] = sign_in_served(bundles, lambda path: get(path).result())
        code, headers = redirect()
        results['http_redirect'] = code in (301, 308) and headers.get('Location') == f'https://{host}/'
        stage = 'app_sign_in'
        results['app_sign_in'] = app_answers(origin(config), session.get('challenge'), context)
    except (OSError, ValueError, RuntimeError, http.client.HTTPException, remote.RemoteError) as failure:
        remote.log('stack_verify', stage, secrets.token_hex(8), started, type(failure).__name__)
    for name in PUBLIC_CHECKS:
        results.setdefault(name, False)
    try:
        text = remote.run(target, ORIGIN_CERTIFICATE.replace('__HOST__', host).replace('__RUNTIME__', SERVER_RUNTIME),
                          'stack_verify', 'origin_certificate', root=True)
        results['origin_strict'] = origin_checks(text, host)
    except remote.RemoteError:
        results['origin_strict'] = False
    try:
        closed, opened, public = exposure(target, config)
    except remote.RemoteError:
        closed, opened, public = False, [], []
    results['origin_closed'] = closed
    return results, dict(public_origin=origin(config), opened_ports=opened, public_bindings=public)


# Phase 10: the edge signs people in through labouffe's identity-maps listener. Each probe runs in the edge container's
# network namespace (nsenter -n: the same routes, DNS and egress the edge has) with the host's OpenSSL, because the edge
# image has no shell or TLS tool; it reads the edge's own installed files from its volume. One request goes through the
# session, because under TLS 1.3 a server refuses a missing client certificate only after the client's handshake ends.
# Only these marker lines leave the VM: never the session output, which carries certificates.
IDENTITY_PROBE = r"""set -u
edge=$(__COMPOSE__ ps -q edge | head -1)
pid=$( [ -n "$edge" ] && docker inspect --format '{{.State.Pid}}' "$edge" || echo 0)
case "$pid" in ''|0|*[!0-9]*) echo "probe edge_not_running"; exit 0 ;; esac
dir=$(docker volume inspect --format '{{.Mountpoint}}' __PROJECT___edge_secrets)
probe() {  # probe <label> [client certificate options]
  label=$1; shift
  out=$(printf 'GET / HTTP/1.1\r\nHost: __HOST__\r\nConnection: close\r\n\r\n' | timeout 20 nsenter -t "$pid" -n \
        openssl s_client -connect __HOST__:__PORT__ __NAME__ -CAfile "$dir/identity-ca.pem" -verify_return_error -ign_eof "$@" 2>&1)
  rc=$?
  c=no; v=no; a=no
  printf '%s\n' "$out" | grep -q '^CONNECTED(' && c=yes
  printf '%s\n' "$out" | grep -q 'Verify return code: 0 (ok)' && v=yes
  # Not anchored: OpenSSL ends the TLS 1.3 session ticket's hex dump without a newline, so the status line starts
  # mid-line (seen against labouffe on 7 Dec 2026).
  printf '%s\n' "$out" | grep -Eq 'HTTP/1\.[01] [0-9]{3} ' && a=yes
  echo "probe $label connected=$c verified=$v answered=$a rc=$rc"
}
probe client -cert "$dir/edge-client.pem" -key "$dir/edge-client-key.pem"
probe stranger
"""
# The stand-in identity (compose.local-identity.json) on the Maps VM: services, volumes, and private files that only it
# used. Its containers and volumes stay behind when the overlay leaves the compose list; `reconcile --apply` removes them.
STANDIN_SERVICES = ('identity', 'identity-database', 'identity-cache')
STANDIN_VOLUMES = tuple(f'{PROJECT}_{name}' for name in ('identity_secrets', 'identity_database'))
STANDIN_PATHS = (*(f'{SERVER_RUNTIME}/private/{name}' for name in (
    'identity-server.pem', 'identity-server-key.pem', 'identity-server.p12', 'identity-trust.p12', 'identity-signing-key.pem',
    'identity-verify-key.pem', 'identity_db_password', 'hmac_secret', 'auction_secret')), f'{SERVER_REPO}/Deployment')
STANDIN_SCRIPT = r"""set -u
docker ps -a --format '{{.Label "com.docker.compose.service"}} {{.ID}}' | while read -r service id; do
  case " __SERVICES__ " in *" $service "*) echo "standin container $service $id" ;; esac
done
for v in __VOLUMES__; do docker volume inspect "$v" >/dev/null 2>&1 && echo "standin volume $v"; done
for p in __PATHS__; do [ -e "$p" ] && echo "standin path $p"; done
true
"""


def identity_probe_script(config):
    settings = identity(config)
    name = f"-verify_ip {settings['host']}" if re.fullmatch(r'[0-9.]+|[0-9a-fA-F:]+', settings['host']) \
        else f"-servername {settings['host']} -verify_hostname {settings['host']}"
    return (IDENTITY_PROBE.replace('__COMPOSE__', COMPOSE).replace('__PROJECT__', PROJECT).replace('__HOST__', settings['host'])
            .replace('__PORT__', str(settings['port'])).replace('__NAME__', name))


def standin_script():
    return (STANDIN_SCRIPT.replace('__SERVICES__', ' '.join(STANDIN_SERVICES)).replace('__VOLUMES__', ' '.join(STANDIN_VOLUMES))
            .replace('__PATHS__', ' '.join(STANDIN_PATHS)))


def identity_checks(probe_text, standin_text):
    """identity_reachable: with the edge's client certificate the labouffe server certificate verifies against the
    configured CA and the listener answers HTTP. identity_refuses_strangers: without one, the same listener is reached
    and answers nothing. no_standin: none of STANDIN_* is left on the VM."""
    probes = {}
    for line in probe_text.splitlines():
        parts = line.split()
        if len(parts) == 6 and parts[0] == 'probe':
            probes[parts[1]] = dict(part.split('=', 1) for part in parts[2:])
    client, stranger = probes.get('client', {}), probes.get('stranger', {})
    leftovers = [line.split(' ', 1)[1] for line in standin_text.splitlines() if line.startswith('standin ')]
    return ({'identity_reachable': client.get('connected') == 'yes' and client.get('verified') == 'yes' and client.get('answered') == 'yes',
             'identity_refuses_strangers': stranger.get('connected') == 'yes' and stranger.get('answered') == 'no',
             'no_standin': not leftovers and 'standin_unchecked' not in standin_text.splitlines()},
            dict(identity_probe={k: v for k, v in probes.items()}, standin_leftovers=leftovers))


def verify(config, target):
    """`stack.py verify`: the public origin, the map data, the labouffe identity checks and the signed-in areas."""
    results, detail = public_verify(config, target)
    live, waited = features_live(config)
    results.update(live)
    detail.update(waited)
    map_data(config)
    results.update(map_verify(config, target, services(target)))
    identity_results, identity_detail = identity_verify(config, target)
    results.update(identity_results)
    detail.update(identity_detail)
    # P14-T005 Phase 1: signed-in areas, their coverage release and Martin's verified TLS (redacted detail only).
    import private_features_check
    private_results, private_detail = private_features_check.run_checks(config, target, area_coverage())
    results.update({f'private:{name}': ok for name, ok in private_results.items()})
    detail['private_features'] = private_detail
    return results, detail


def identity_verify(config, target):
    """Phase 10 checks on the VM. A failed remote call is a named False for its checks, never a crash."""
    started = time.monotonic()
    try:
        probe = remote.run(target, identity_probe_script(config), 'stack_verify', 'identity_probe', root=True, timeout=120)
    except remote.RemoteError as failure:
        remote.log('stack_verify', 'identity_probe', secrets.token_hex(8), started, failure.kind)
        probe = ''
    try:
        standin = remote.run(target, standin_script(), 'stack_verify', 'standin', root=True)
    except remote.RemoteError as failure:
        remote.log('stack_verify', 'standin', secrets.token_hex(8), started, failure.kind)
        standin = 'standin_unchecked'
    return identity_checks(probe, standin)


MAP_CHECKS = ('basemap_tilejson', 'tile', 'tile_range', 'tile_conditional', 'release', 'glyphs', 'admission', 'attribution',
              'coverage', 'origin_tiles', 'profile_health')
# Written by scripts/mapassets/glyphs.py: every glyph range of the bundle, and the font stack its styles name. MapLibre asks
# for glyphs/<the stack, URL-escaped>/<range>.pbf.
GLYPH_LOCK = ROOT/'scripts/mapassets/glyph-lock.json'
VECTOR_TILE = 'application/vnd.mapbox-vector-tile'


def coverage_tiles(snapshot):
    """The pinned samples a deploy must serve: of the real basemap, every one from zoom 8 up (tiles over India)."""
    return [t for t in snapshot['tiles'] if t['z'] >= 8] if stack_build.is_real(snapshot) else snapshot['tiles'][-1:]


def origin_tiles(target, host, snapshot, snapshot_raw):
    """The VM itself serves the pinned tiles. Cloudflare caches public tiles (Phase 8 H8d) and their URLs change only with
    the release, so the reads through the hostname can all pass while Martin or maps-public answers nothing."""
    started, failure = time.monotonic(), None
    try:
        prefix = stack_build.tile_url('', snapshot_raw).removesuffix('basemap.json') + 'tiles'
        expected = {f"{prefix}/{t['z']}/{t['x']}/{t['y']}.mvt": t['sha256'] for t in coverage_tiles(snapshot)}
        script = origin_probe.script(origin_probe.TILES, host, f'{SERVER_RUNTIME}/private/origin.crt', paths=sorted(expected))
        failure = origin_probe.tile_failure(remote.run(target, script, 'stack_verify', 'origin_tiles_probe', root=True), expected)
    except (remote.RemoteError, stack_build.AdmissionRefused, KeyError, ValueError) as error:
        failure = getattr(error, 'kind', type(error).__name__)
    if failure:
        remote.log('stack_verify', 'origin_tiles', secrets.token_hex(8), started, failure)
    return failure is None


def map_verify(config, target, found):
    """Phase 9, through the public hostname: the TileJSON of the prepared snapshot, one advertised tile (MIME, encoding,
    range and conditional requests), the asset release the web build embedded, admission of every served manifest, the
    same tiles read on the VM past Cloudflare's cache (origin_tiles), and the map-data services running without restarts.
    `found` is services(target). Every failure is a named False."""
    import http.client
    import ssl
    host, base = config['public_hostname'], origin(config)
    snapshot_raw = (RUNTIME/stack_build.SNAPSHOT).read_bytes()
    bundle_raw = (RUNTIME/stack_build.BUNDLE).read_bytes()
    revision, release_url = stack_build.release(base, snapshot_raw, bundle_raw)
    snapshot = json.loads(snapshot_raw)
    results = dict.fromkeys(MAP_CHECKS, False)
    context = ssl.create_default_context()
    started = time.monotonic()

    def decoded(headers, body):
        return gzip.decompress(body) if headers.get('Content-Encoding') == 'gzip' else body
    real = False
    try:
        real = stack_build.is_real(snapshot)
    except stack_build.AdmissionRefused:
        pass
    try:
        results['admission'] = all(stack_build.admit(raw, label) is not None
                                   for raw, label in ((snapshot_raw, 'snapshot'), (bundle_raw, 'bundle')))
    except stack_build.AdmissionRefused:
        results['admission'] = False
    try:
        with web_reader(host, context, 16 << 20) as get:  # national tiles reach 7.5 MiB decoded
            tilejson_path = stack_build.tile_url(base, snapshot_raw)[len(base):]
            status, headers, body = get(tilejson_path).result()
            document = json.loads(body) if status == 200 else {}
            tiles = document.get('tiles') or []
            results['basemap_tilejson'] = status == 200 and 'application/json' in (headers.get('Content-Type') or '') \
                and bool(tiles) and all(url.startswith(base + '/public/') for url in tiles)
            first = next((t for t in snapshot['tiles'] if t['z'] == 12), snapshot['tiles'][-1])

            def address(t):
                return tiles[0][len(base):].replace('{z}', str(t['z'])).replace('{x}', str(t['x'])).replace('{y}', str(t['y']))
            tile_path = address(first)
            status, headers, body = get(tile_path, {'Accept-Encoding': 'gzip'}).result()
            encoding = headers.get('Content-Encoding') or 'identity'
            etag = headers.get('ETag')
            results['tile'] = status == 200 and (headers.get('Content-Type') or '').startswith(VECTOR_TILE) \
                and encoding in ('gzip', 'identity') \
                and stack_build.sha256(decoded(headers, body)) == first['sha256']  # the exact tile the manifest pins
            credit = document.get('attribution') or ''
            results['attribution'] = ('OpenStreetMap' in credit and 'ODbL' in credit) if real else 'synthetic' in credit
            # Tiles over India, through the production chain: every pinned sample from zoom 8 up answers with its own bytes.
            wide = coverage_tiles(snapshot) if real else [first]
            sampled = [(t, get(address(t), {'Accept-Encoding': 'gzip'})) for t in wide]
            conditional = get(tile_path, {'Accept-Encoding': 'gzip', 'If-None-Match': etag or '"none"'})
            archive = tilejson_path.replace('/basemap.json', '/basemap.pmtiles')
            ranged, released = get(archive, {'Range': 'bytes=0-6'}), get(release_url[len(base):])
            results['coverage'] = bool(wide)
            for t, answer in sampled:
                code, tile_headers, tile_body = answer.result()
                results['coverage'] = results['coverage'] and code == 200 \
                    and stack_build.sha256(decoded(tile_headers, tile_body)) == t['sha256']
            code, _, _ = conditional.result()
            results['tile_conditional'] = bool(etag) and code == 304
            code, headers, body = ranged.result()
            # The synthetic fixture range-serves its PMTiles archive; the national build has none (404 is the contract).
            results['tile_range'] = code == 404 if real else code == 206 and body == b'PMTiles'
            status, headers, body = released.result()
            served = json.loads(body) if status == 200 else {}
            built = (RUNTIME/'web').rglob('*.js')
            embedded = any(release_url.encode() in path.read_bytes() for path in built)
            results['release'] = status == 200 and served.get('revision') == revision and embedded
            # Every glyph range the bundle names answers at the URL the browser uses, with the pinned bytes. On 6 December 2026
            # staging answered 404 for 256-511 and 8192-8447, which the bundle did not then carry.
            files = json.loads(bundle_raw)['files']
            ranges = {name: row['sha256'] for name, row in files.items() if name.startswith('glyphs/')}
            lock = json.loads(GLYPH_LOCK.read_text())
            stack = urllib.parse.quote(','.join(lock['stack']), safe=',')
            locked = {f'glyphs/{label}.pbf' for label in lock['ranges']}
            intact = bool(ranges) and set(ranges) == locked  # every range a pinned font covers, nothing else
            glyphs = [(digest, get(f'/assets/{revision}/glyphs/{stack}/{name[len("glyphs/"):]}'))
                      for name, digest in sorted(ranges.items())]
            for digest, answer in glyphs:
                code, glyph_headers, glyph_body = answer.result()
                intact = intact and code == 200 and stack_build.sha256(glyph_body) == digest \
                    and (glyph_headers.get('Content-Type') or '').startswith('application/x-protobuf')
            results['glyphs'] = intact  # only now: a range that never answered must not leave the check true
            results['admission'] = results['admission'] and served.get('synthetic') is (not real) \
                and served.get('production_admitted') is real
    except (OSError, ValueError, KeyError, IndexError, http.client.HTTPException) as failure:
        remote.log('stack_verify', 'map_data', secrets.token_hex(8), started, type(failure).__name__)
    results['origin_tiles'] = origin_tiles(target, host, snapshot, snapshot_raw)
    results['profile_health'] = all(found.get(name, {}).get('state') == 'running' and found[name]['restarts'] == 0
                                    for name in ('public', 'assets', 'martin'))
    return {f'map:{name}': value for name, value in results.items()}


# ---------------------------------------------------------------- Phase 11: operate, deploy and recover
def remote_compose(target, script, operation, stage, **kwargs):
    return remote.run(target, script.replace('__COMPOSE__', COMPOSE), operation, stage, root=True, **kwargs)


def deploy(config, target, images, rollback=None):
    """pins --check, gates, configure, pull, up, images --check, UTC, verify (through the hostname). A changing stage
    is `reused` when its exact inputs are already applied; checks always run. Gates refuse before contacting the VM.
    The calls share one SSH connection, opened by the first of them.
    A raising run carries `deploy_record` (stages reached, the stage it stopped in, a named error) for its receipt."""
    stages, started, timings, passes = {}, stamp(), Timings(), len(secrets_passes)
    try:
        with remote.shared_connection(target):
            outcome = run_deploy(config, target, images, rollback, stages, started, timings)
        return dict(outcome, secrets_passes=len(secrets_passes) - passes, **timings.record())
    except Exception as failure:
        if isinstance(failure, remote.RemoteError):
            error = f'remote:{failure.kind}'
        elif isinstance(failure, (CheckFailed, operate.GateRefused)):
            error = str(failure)  # named kinds this module raises
        else:
            error = type(failure).__name__  # arbitrary exception text never reaches a receipt
        failure.deploy_record = dict(started=started, stages=dict(stages), rollback=rollback, passed=False,
                                     failed_stage=operate.failed_stage(stages), error=error,
                                     secrets_passes=len(secrets_passes) - passes, **timings.record())
        raise


def require_basemap_fits(target, config):
    text = remote.run(target, f'stat -c %s {basemap_dir(config)}/basemap.mbtiles', 'stack_deploy', 'basemap_size', root=True).strip()
    refusal = operate.basemap_refusal(int(text) if text.isdigit() else None, operate.martin_limit())
    if refusal:
        raise CheckFailed(refusal)


def run_deploy(config, target, images, rollback, stages, started, timings=None):
    timings = timings or Timings()
    with timings.part('gates'):
        if rollback:
            earlier = operate.previous_pin(rollback)
            try:
                pin = pins.parse(rollback, earlier)
            except pins.PinError as failure:
                reason = str(failure).removeprefix(f'{rollback}: ')
                raise CheckFailed(f'rollback_unavailable:{rollback}: the earlier pin is refused, {reason}') from None
            if rollback == 'release':
                shown = subprocess.run(['git', 'show', f"{pin['commit']}:config/deploy/national-services.json"], cwd=ROOT,
                                       capture_output=True, text=True)
                try:
                    if shown.returncode:
                        raise national_services.Refused('its commit is not in this checkout')
                    national_services.restore_serving(shown.stdout)
                except national_services.Refused as refusal:
                    raise CheckFailed(f'rollback_unavailable:release: {refusal}') from None
            (pins.PINS/f'{rollback}.env').write_text(earlier)
            images = pins.compose_images()
        _, failures = pins.load()
        if failures:
            raise CheckFailed('; '.join(failures))
        stages['pins'] = 'checked'
        env = dict(line.split('=', 1) for line in environment(None, config, images).splitlines())
        refused = operate.gates(env)
        if refused:
            raise CheckFailed('deploy_gates ' + ' '.join(refused))
        schedule_script(target, backup_settings())  # refuses a switch turned on without a backup location
        require_basemap_fits(target, config)
        stages['gates'] = 'checked'
    with timings.part('inventory'):
        before = operate.parse_containers(remote_compose(target, operate.CONTAINERS, 'stack_deploy', 'containers'))
        images_before = set(remote.run(target, operate.IMAGE_IDS, 'stack_deploy', 'images_before', root=True).split())
    with timings.part('configure'):
        outcome = configure(config, target, images, None, timings)
        stages['configure'] = 'done' if outcome['paths_changed'] else 'reused'
        changed_paths = outcome.get('changed_paths', [])
    # The deploy's one secrets pass, `up` included. Before pull: compose resolves every variable, and secrets.env (written
    # by the vault_secrets.sh configure just placed) must already hold any new secret variable. On 3 Dec the first deploy
    # failed at pull on MAPS_MARTIN_DSN.
    with timings.part('secrets_vault'):
        secrets_vault(target)  # idempotent; a rotated Vault value restarts its readers below
    with timings.part('secrets_certificates'):
        secrets_certificates(config, target)
    # The CA key search runs beside the pull, and starts only now: internal_ca.sh may just have rotated the key. Leaving
    # the block joins the thread, so a failing pull waits for it and still raises its own error.
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as worker:
        search = worker.submit(timings.beside, 'ca_key_search', ca_key_search, target)
        with timings.part('pull'):
            remote_compose(target, f'__COMPOSE__ {PULL}', 'stack_deploy', 'pull', timeout=900)
            pulled = len(set(remote.run(target, operate.IMAGE_IDS, 'stack_deploy', 'images_after', root=True).split()) - images_before)
            stages['pull'] = 'done' if pulled else 'reused'
        with timings.part('ca_key_search_wait'):
            ca_key_copies = search.result()  # a refusal stops the deploy before anything decides on `up`
    with timings.part('national_files'):
        deliver_national(target)
    with timings.part('up'):
        pinned = image_checks(running_images(target), images)
        healthy = status_checks(services(target))
        current, inputs_before = rollout_state(target)
        booted = boot_checks(remote.run(target, BOOT_CHECK, 'stack_deploy', 'boot_pending', root=True))  # `up` writes the unit
        if all(current.values()) and all(pinned.values()) and all(healthy.values()) and all(booted.values()):
            stages['up'] = 'reused'
        else:
            up(config, target, images)
            stages['up'] = 'done'
    with timings.part('images'):
        checks = dict(status_checks(services(target)))
        checks.update(image_checks(running_images(target), images))
        current, inputs_after = rollout_state(target)
        checks.update(current)
        mounted, mounts_differ = mount_checks(target, managed(config, None, images))
        checks.update(mounted)
        stages['images'] = 'checked'
    with timings.part('utc'):
        checks.update(operate.utc_checks(remote_compose(target, operate.UTC_SCRIPT, 'stack_deploy', 'utc')))
        checks.update(boot_checks(remote.run(target, BOOT_CHECK, 'stack_deploy', 'boot_unit', root=True)))
        stages['utc'] = 'checked'
    with timings.part('backups'):
        checks.update(schedule_backups(target))
        stages['backups'] = 'checked'
    with timings.part('logs'):
        checks.update(schedule_logs(config, target))
        stages['logs'] = 'checked'
    with timings.part('search_loaded'):
        results, loaded = search_loaded(target)
        checks.update(results)
    with timings.part('features'):
        results, waited = features_live(config)
        checks.update(results)
    with timings.part('public_checks'):
        results, detail = public_verify(config, target)
        checks.update(results)
        detail.update(loaded, **waited)
    with timings.part('map_checks'):
        checks.update(map_verify(config, target, services(target)))
    with timings.part('identity_checks'):
        identity_results, identity_detail = identity_verify(config, target)
        checks.update(identity_results)
        detail.update(identity_detail)
        stages['verify'] = 'checked'
    with timings.part('inventory'):
        after = operate.parse_containers(remote_compose(target, operate.CONTAINERS, 'stack_deploy', 'containers'))
    return dict(started=started, stages=stages, rollback=rollback, pulled=pulled, changed_paths=changed_paths, containers_before=before,
                ca_key_copies=ca_key_copies, inputs_before=inputs_before, inputs_after=inputs_after, mounts_differ=mounts_differ,
                restart_reasons=restart_reasons(inputs_before, inputs_after),
                containers_after=after, recreated=sorted(n for n in after if before.get(n) != after[n]),
                passed=all(checks.values()), checks=checks, **detail)


def reconcile(target, images, apply=False):
    found = services(target)
    results, undeclared = operate.reconcile(found, expected_services(), image_checks(running_images(target), images))
    leftovers = [line.split(' ', 1)[1] for line in remote.run(target, standin_script(), 'stack_reconcile', 'standin',
                                                                 root=True).splitlines() if line.startswith('standin ')]
    results['no_standin'] = not leftovers
    removed = []
    if apply and undeclared:
        # Undeclared services are not in the compose files, so they are found by the project's service label.
        script = '; '.join(f"docker ps -aq --filter label=com.docker.compose.project={PROJECT} "
                           f"--filter label=com.docker.compose.service={name} | xargs -r docker rm -f"
                           for name in undeclared if re.fullmatch(r'[a-z0-9-]+', name))
        remote_compose(target, script, 'stack_reconcile', 'apply')
        removed = undeclared
    if apply and leftovers:
        # After the containers: a volume in use cannot be removed. Only the fixed STANDIN_* names, never a pattern.
        remote.run(target, f"docker volume rm --force {' '.join(STANDIN_VOLUMES)} >/dev/null; rm -rf {' '.join(STANDIN_PATHS)}",
                   'stack_reconcile', 'remove_standin', root=True)
        removed = removed + leftovers
    return results, dict(undeclared=undeclared, standin_leftovers=leftovers, removed=removed)


def prune(config, target, apply=False):
    found, failures = pins.load()
    if failures:
        raise CheckFailed('; '.join(failures))
    # The current release and the one before it stay on the host, so a rollback never waits for the registry.
    digests = {pin['digest'] for pin in found.values()} | operate.rollback_digests(found)
    text = remote.run(target, operate.PRUNE_LIST, 'stack_prune', 'list', root=True)
    candidates = operate.prune_candidates(text, config['registry'], digests)
    if apply and candidates:
        remote.run(target, 'docker image rm ' + ' '.join(candidates), 'stack_prune', 'apply', root=True, timeout=300)
    return dict(unreferenced=candidates, removed=candidates if apply else [])


BACKUPS = f'{SERVER_ROOT}/backups'
LOGS = f'{SERVER_ROOT}/logs'


def backup_bucket(target):
    bucket, namespace = target.get('maps_backup_bucket'), target.get('maps_backup_namespace')
    if not bucket or not namespace:
        raise CheckFailed('backup_bucket_missing (H11a: bucket and namespace not recorded in target.json)')
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,256}', bucket) or not re.fullmatch(r'[a-z0-9]{1,64}', namespace):
        raise CheckFailed('backup_bucket_invalid')
    return bucket, namespace


BACKUP_CONFIG = ROOT/'config/deploy/backup.json'
OBJECTIVES = ROOT/'config/operator/recovery-objectives.v1.json'


def backup_settings(path=None):
    """The backup switch and schedule. Anything but a plain true is off or refused, never guessed."""
    value = json.loads((path or BACKUP_CONFIG).read_text())
    counts = [value.get('keep_hourly'), value.get('keep_daily')]
    if type(value.get('enabled')) is not bool or value.get('on_calendar') != 'hourly' or any(type(n) is not int or n < 1 for n in counts):
        raise CheckFailed('backup_config_invalid')
    return value


def backup_script(target, settings):
    if not settings['enabled']:
        raise CheckFailed('backups_off (config/deploy/backup.json: turned on only when the user provides a backup location)')
    bucket, namespace = backup_bucket(target)
    return operate.render(operate.BACKUP_SCRIPT, compose=COMPOSE, backups=BACKUPS, namespace=namespace, bucket=bucket,
                          volume=f'{PROJECT}_security_journal', hourly=settings['keep_hourly'], daily=settings['keep_daily'])


def backup(target, local=False):
    script = operate.render(operate.BACKUP_LOCAL_SCRIPT, compose=COMPOSE, backups=BACKUPS) if local \
        else backup_script(target, backup_settings())
    return remote.run(target, script, 'stack_backup', 'dump_upload', root=True, timeout=1800, retain_stderr=False).strip()


def schedule_files(target, settings):
    """server path -> text of what the hourly backup is made of; nothing when the switch is off."""
    if not settings['enabled']:
        return {}
    unit = f'/etc/systemd/system/{operate.BACKUP_NAME}'
    return {f'{BACKUPS}/backup.sh': backup_script(target, settings),
            f'{unit}.service': operate.render(operate.BACKUP_UNIT, backups=BACKUPS),
            f'{unit}.timer': operate.render(operate.BACKUP_TIMER, calendar=settings['on_calendar'])}


def schedule_script(target, settings):
    """Installs the hourly timer when the switch is on; removes it when off."""
    if not settings['enabled']:
        return operate.render(operate.BACKUP_OFF_SCRIPT, name=operate.BACKUP_NAME, backups=BACKUPS)
    run, unit, timer = (base64.b64encode(text.encode()).decode() for text in schedule_files(target, settings).values())
    return operate.render(operate.BACKUP_ON_SCRIPT, name=operate.BACKUP_NAME, backups=BACKUPS, run=run, unit=unit, timer=timer)


def backup_status(target, settings):
    text = remote.run(target, operate.render(operate.BACKUP_CHECK_SCRIPT, name=operate.BACKUP_NAME, backups=BACKUPS), 'stack_backup', 'check', root=True)
    return operate.backup_checks(text, settings['enabled'], json.loads(OBJECTIVES.read_text())['rpo_s'])


def schedule_backups(target):
    settings = backup_settings()
    remote.run(target, schedule_script(target, settings), 'stack_backup', 'schedule', root=True)
    return backup_status(target, settings)


def log_files(config):
    """server path -> text of the daily job that keeps the services' logs for `service_log_days`."""
    values, unit = dict(logs=LOGS, project=PROJECT, days=config['service_log_days']), f'/etc/systemd/system/{operate.LOGS_NAME}'
    return {f'{LOGS}/log_age.py': (ROOT/'scripts/deploy/log_age.py').read_text(),
            f'{unit}.service': operate.render(operate.LOGS_UNIT, **values),
            f'{unit}.timer': operate.LOGS_TIMER}


def log_schedule_script(config):
    run, unit, timer = (base64.b64encode(text.encode()).decode() for text in log_files(config).values())
    return operate.render(operate.LOGS_SCRIPT, logs=LOGS, name=operate.LOGS_NAME, run=run, unit=unit, timer=timer)


def log_status(config, target):
    script = operate.render(operate.LOGS_CHECK_SCRIPT, logs=LOGS, name=operate.LOGS_NAME, project=PROJECT, days=config['service_log_days'])
    return operate.log_checks(remote.run(target, script, 'stack_logs', 'check', root=True))


def schedule_logs(config, target):
    remote.run(target, log_schedule_script(config), 'stack_logs', 'schedule', root=True)
    return log_status(config, target)


def fetch_backup(target, name):
    if not re.fullmatch(r'latest|maps-[0-9]{8}T[0-9]{6}Z\.dump', name):
        raise CheckFailed('restore_name_invalid')
    bucket, namespace = backup_bucket(target)
    script = operate.render(operate.FETCH_SCRIPT, backups=BACKUPS, namespace=namespace, bucket=bucket, name=name)
    return remote.run(target, script, 'stack_backup', 'fetch', root=True, timeout=1800, retain_stderr=False).strip()


def restore_check(target, name, local=False):
    if not re.fullmatch(r'latest|maps-[0-9]{8}T[0-9]{6}Z\.dump', name):
        raise CheckFailed('restore_name_invalid')
    bucket, namespace = ('-', '-') if local else backup_bucket(target)
    script = operate.render(operate.RESTORE_SCRIPT, compose=COMPOSE, project=operate.RESTORE_PROJECT, name=name,
                            source='local' if local else 'bucket', namespace=namespace, bucket=bucket, backups=BACKUPS,
                            version=operate.VERSION_SQL, counts=operate.COUNTS_SQL)
    text = remote.run(target, script, 'stack_restore_check', 'restore', root=True, timeout=1800, retain_stderr=False)
    return operate.restore_checks(text), [line for line in text.splitlines() if line.startswith(('backup=', 'differs:', 'failed:', 'tables='))]


def reboot_check(config, target):
    """Reboot, wait for SSH, then host_setup --check, status and verify must pass, and every feature must be back."""
    # Without the boot unit the daemon restarts containers unordered (20261203T050311Z); refuse before rebooting.
    if not boot_checks(remote.run(target, BOOT_CHECK, 'stack_reboot', 'boot_unit', root=True))['boot_unit']:
        raise CheckFailed('boot_unit_inactive: run stack.py up (it installs and activates the unit) before reboot-check')
    try:
        remote.run(target, 'systemd-run --on-active=2 /bin/systemctl reboot', 'stack_reboot', 'reboot', root=True)
    except remote.RemoteError:
        pass
    time.sleep(30)
    deadline = time.monotonic() + 600
    while True:
        try:
            if remote.run(target, 'echo up', 'stack_reboot', 'wait', timeout=30).strip() == 'up':
                break
        except remote.RemoteError:
            pass
        if time.monotonic() > deadline:
            raise CheckFailed('reboot_ssh_timeout')
        time.sleep(10)
    host = subprocess.run([sys.executable, str(ROOT/'scripts/deploy/host_setup.py'), '--check'], capture_output=True, text=True)
    deadline = time.monotonic() + 600
    while True:
        status = status_checks(services(target))
        if all(status.values()) or time.monotonic() > deadline:
            break
        time.sleep(15)
    live, _ = features_live(config)  # before the wait for search: its log line says how long the features were away
    loaded, _ = search_loaded(target)
    results = {**live, **loaded, **public_verify(config, target)[0]}
    results.update(map_verify(config, target, services(target)))
    results.update(identity_verify(config, target)[0])
    results.update(boot_checks(remote.run(target, BOOT_CHECK, 'stack_reboot', 'boot_unit', root=True)))
    checks = {'host_setup_check': host.returncode == 0, **status, **results}
    return checks


def pins_digest():
    """One hash over every pin file, so a receipt names the exact images it ran against."""
    return sha256_text(''.join(f'{p.name}\n{p.read_text()}' for p in sorted(pins.PINS.glob('*.env'))))


def receipt(kind, payload):
    folder = {'configure': 'config', 'up': 'stack', 'verify': 'stack', 'deploy': 'stack', 'restore-check': 'backup',
              'reboot-check': 'host'}.get(kind, 'images')
    out = ROOT/'evidence/deploy/oracle-staging'/folder/f'{stamp()}-{kind}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(schema_version=1, kind=kind, pins_sha256=pins_digest(), **payload), indent=2) + '\n')
    return out.relative_to(ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['configure', 'up', 'down', 'status', 'images', 'verify', 'secrets', 'deploy',
                                           'reconcile', 'prune', 'backup', 'backup-schedule', 'backup-fetch', 'restore-check',
                                           'reboot-check', 'web'])
    parser.add_argument('name', nargs='?', help='restore-check, backup-fetch: a backup name (maps-<UTC>.dump) or latest')
    parser.add_argument('--rollback', metavar='IMAGE', choices=sorted(pins.IMAGES), help='deploy: the previous pin of IMAGE')
    parser.add_argument('--apply', action='store_true', help='reconcile/prune: remove what the report lists')
    parser.add_argument('--local', action='store_true', help='backup: dump on the VM only, no upload; restore-check: a dump kept on the VM (drill only)')
    parser.add_argument('--fixtures', type=Path, help='configure: a directory holding public-maps/ and map-assets/ '
                        '(default: the pinned owned synthetic fixtures); refused unless synthetic and not production-admitted')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--expect-noop', action='store_true')
    args = parser.parse_args()
    config = load_config()
    lis.RUNTIME = RUNTIME  # where the imported builders write their failure log
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        if args.action == 'web':  # ship.py runs this beside the publish run: no pins, target file, server or receipt
            with contextlib.redirect_stdout(sys.stderr):  # the builder's progress lines; stdout carries the answer only
                map_data(config)
                rebuilt = build_web(config)
            print(json.dumps(dict(web_rebuilt=rebuilt)))
            return 0
        try:
            images = pins.compose_images()
        except pins.PinError as failure:
            print(f'pins: {failure}', file=sys.stderr)
            return 1
        target = remote.load_target()
        if args.action == 'secrets':
            print(maintain_secrets(config, target, check=args.check).strip())
            return 0
        if args.action == 'deploy':
            try:
                outcome = deploy(config, target, images, args.rollback)
            except Exception as failure:
                if hasattr(failure, 'deploy_record'):
                    print(receipt('deploy', failure.deploy_record), file=sys.stderr)
                    operate.write_log(ROOT/'evidence/deploy/oracle-staging/stack', ROOT)
                raise
            results = outcome['checks']
            noop = operate.expect_noop(outcome)
            path = receipt('deploy', dict(outcome, expect_noop=noop))
            operate.write_log(ROOT/'evidence/deploy/oracle-staging/stack', ROOT)
            print(json.dumps(dict(stages=outcome['stages'], pulled=outcome['pulled'], recreated=outcome['recreated'],
                                  restart_reasons=outcome['restart_reasons'])))
            print(path)
            if args.expect_noop and not noop:
                for name in sorted(results):
                    print(f"{'ok  ' if results[name] else 'FAIL'} {name}")
                print('FAIL expect_noop', file=sys.stderr)
                return 1
        elif args.action == 'reconcile':
            results, detail = reconcile(target, images, args.apply)
            print(json.dumps(detail))
        elif args.action == 'prune':
            print(json.dumps(prune(config, target, args.apply)))
            return 0
        elif args.action == 'backup':
            print(backup(target, args.local))
            return 0
        elif args.action == 'backup-fetch':
            print(fetch_backup(target, args.name or 'latest'))
            return 0
        elif args.action == 'backup-schedule':
            results = schedule_backups(target)
        elif args.action == 'restore-check':
            results, lines = restore_check(target, args.name or 'latest', args.local)
            print('\n'.join(lines))
            print(receipt('restore-check', dict(checks=results, lines=lines)))
        elif args.action == 'reboot-check':
            results = reboot_check(config, target)
            print(receipt('reboot-check', dict(checks=results)))
        elif args.action == 'up':
            maintain_secrets(config, target)
            outcome = up(config, target, images)
            results = dict(status_checks(services(target)), **rollout_state(target)[0])
            print(json.dumps(outcome))
            print(receipt('up', dict(**outcome, checks=results)))
        elif args.action == 'status':
            results = status_checks(services(target))
            results.update(backup_status(target, backup_settings()))
            results.update(log_status(config, target))
        elif args.action == 'images':
            results = image_checks(running_images(target), images)
            print(receipt('images', dict(checks=results)))
        elif args.action == 'down':
            remote.run(target, f'{COMPOSE} down --remove-orphans', 'stack_down', 'compose_down', timeout=300, root=True)
            print('stopped; volumes (databases, proxy certificates) kept')
            return 0
        elif args.action == 'verify':
            results, detail = verify(config, target)
            print(receipt('verify', dict(checks=results, **detail)))
        elif args.action == 'configure':
            if args.check or args.expect_noop:
                map_data(config, args.fixtures)
            if args.expect_noop:
                differ = differences(expected_listing(managed(config, None, images)), remote_listing(target))
                print(json.dumps(dict(would_change=differ)))
                return 1 if differ else 0
            if not args.check:
                outcome = configure(config, target, images, args.fixtures)
                print(json.dumps(outcome))
                print(receipt('configure', outcome))
            results, differ = configure_checks(config, target, images)
            for path in differ:
                print(f'differs: {path}')
    except CheckFailed as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 2
    except stack_build.AdmissionRefused as failure:  # before anything is prepared, built or sent
        print(f'map data refused: {failure}', file=sys.stderr)
        return 1
    except ValueError as failure:  # cloudflare_ranges.pinned: an edited or corrupted range pin
        print(f'stack refused: {failure}', file=sys.stderr)
        return 1
    except remote.RemoteError as failure:
        print(f'stack failed: {failure.kind}', file=sys.stderr)
        return 1
    for name in sorted(results):
        print(f"{'ok  ' if results[name] else 'FAIL'} {name}")
    return 0 if all(results.values()) else 2


if __name__ == '__main__':
    sys.exit(main())
