#!/usr/bin/env python3
"""Run the Maps stack on the deployment target from the registry images pinned in deploy/pins/ (pins.py).

  python3 scripts/deploy/stack.py configure [--check|--expect-noop]   # send non-secret configuration and the web build
  python3 scripts/deploy/stack.py up        # pull the pinned images, copy maps-db out of the tools image, start
  python3 scripts/deploy/stack.py images    # every running container has its pinned digest and linux/arm64
  python3 scripts/deploy/stack.py status | verify [--origin URL] | down | otp | tunnel | secrets [--check]

Images are built only by .github/workflows/publish-images.yml. The web build and certificate helpers are imported from
scripts/dev/local_identity_stack.py (CP-045). Exit codes: 0 ok, 2 a check failed (named), 1 error.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'dev'))
import remote  # noqa: E402
import pins  # noqa: E402
import local_identity_stack as lis  # noqa: E402

ROOT = remote.ROOT
CONFIG = ROOT/'config/deploy/oracle-staging.json'
JAVA_PINS = ROOT/'deploy/java-integration.json'
RUNTIME = ROOT/'.tools/deploy/oracle-staging'


class CheckFailed(Exception):
    pass


def load_config():
    return json.loads(CONFIG.read_text())


def git(repo, *args):
    return subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


# ---------------------------------------------------------------- Phase 4: configuration, secrets and certificates
# Local mirror of the server's runtime directory. Only MANAGED paths are sent; the CA key, CSRs and state stay here.
PRIVATE = RUNTIME/'private'
STATE = PRIVATE/'state.json'
SERVER_ROOT = '/opt/maps'
SERVER_RUNTIME = f'{SERVER_ROOT}/runtime'
SERVER_REPO = f'{SERVER_ROOT}/repo'
AUTHORITY, AUDIENCE = 'https://identity.local/maps', 'maps-local'
SECRET_NAMES = ('store_password', 'database_password', 'relay_password', 'identity_db_password', 'hmac_secret',
                'auction_secret', 'client_key_secret')
SECRET_ENV = {'MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD', 'MAPS_GATEWAY_CLIENT_KEY_SECRET', 'MAPS_LOCAL_STORE_PASSWORD',
              'MAPS_LOCAL_IDENTITY_DB_PASSWORD', 'MAPS_LOCAL_IDENTITY_HMAC_SECRET', 'MAPS_LOCAL_AUCTION_TOKEN_SECRET'}
# Exactly the files deploy/install-secrets.sh places, plus the compose secret. Nothing else leaves this Mac.
SENT_PRIVATE = ('java-adapter.json', 'identity-ca.pem', 'edge-client.pem', 'edge-client-key.pem', 'relay-dsn', 'relay-aes-key',
                'edge-server.pem', 'edge-server-key.pem', 'gateway-ca.pem', 'database-ca.pem', 'security-journal-key',
                'gateway-client.p12', 'edge-ca.pem', 'database-server.pem', 'database-server-key.pem',
                'identity-server.p12', 'identity-trust.p12', 'identity-signing-key.pem', 'identity-verify-key.pem',
                'database_password')
# Postgres reads POSTGRES_PASSWORD_FILE after dropping to uid 999; on Linux a root-only bind-mounted file is unreadable.
PRIVATE_OWNER = {'database_password': (999, 0o400)}
LEAVES = {'edge-client': 'URI:spiffe://maps.local/edge', 'edge-server': 'DNS:edge', 'database-server': 'DNS:database'}
STORES = {'gateway-client': 'URI:spiffe://maps.local/gateway', 'identity-server': 'DNS:identity,DNS:localhost'}


def openssl(*args):
    subprocess.run(['openssl', *[str(a) for a in args]], check=True, capture_output=True)


def origin(config):
    if config['access_mode'] == 'https':
        return f"https://{config['public_hostname']}"
    if config['access_mode'] == 'tunnel':
        return f"https://localhost:{config['tunnel_port']}"
    raise CheckFailed('access_mode_invalid')


def adapter(state, config):
    return json.dumps({
        'identity': {'url': 'https://identity:8446', 'authority': AUTHORITY, 'audience': AUDIENCE, 'ca_file': '/run/maps/identity-ca.pem',
                     'certificate_file': '/run/maps/edge-client.pem', 'key_file': '/run/maps/edge-client-key.pem'},
        'public_origin': origin(config), 'base_path': '/', 'gateway_peer_uri': 'spiffe://maps.local/gateway',
        'relay_dsn_file': '/run/maps/relay-dsn', 'relay_key_file': '/run/maps/relay-aes-key', 'capacity': 1000,
        'listener': {'certificate_file': '/run/maps/edge-server.pem', 'key_file': '/run/maps/edge-server-key.pem',
                     'client_ca_file': '/run/maps/gateway-ca.pem'}}, indent=2)


def environment(state, config, images):
    """compose.env: every variable both compose files require. Map-data images stay 'unused' until Phase 6."""
    refs = dict(images)  # compose variable -> registry/maps/<name>:<tag>@<digest> (pins.compose_images)
    public = config['access_mode'] == 'https'
    values = dict(
        MAPS_REPO_ROOT=SERVER_REPO, MAPS_RUNTIME_DIR=SERVER_RUNTIME,
        MAPS_PUBLIC_HOST=config.get('public_hostname', 'localhost'), MAPS_PUBLIC_ORIGIN=origin(config),
        MAPS_PROXY_HTTPS_BIND='0.0.0.0:443' if public else f"127.0.0.1:{config['tunnel_port']}",
        MAPS_PROXY_HTTP_BIND='0.0.0.0:80' if public else f"127.0.0.1:{config['http_loopback_port']}",
        MAPS_CLOUDFLARE_RANGES=' '.join(config.get('cloudflare_ipv4', [])),
        **refs,
        MAPS_LOCAL_IDENTITY_PORT=str(config['identity_loopback_port']),
        MAPS_LOCAL_IDENTITY_SETTINGS=f'{SERVER_REPO}/Deployment/identity-service.yml', MAPS_LOCAL_IDENTITY_AUTHORITY=AUTHORITY,
        MAPS_LOCAL_IDENTITY_AUDIENCE=AUDIENCE,
        MAPS_PUBLIC_IMAGE='unused', MAPS_ASSETS_IMAGE='unused', MAPS_MARTIN_IMAGE='unused', MAPS_MARTIN_DSN='unused')
    return ''.join(f'{key}={value}\n' for key, value in values.items())


def required_variables():
    """Every ${NAME...} the two compose files use, by a JSON walk (not grep): NAME -> required (has :?)."""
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
    for name in ('compose.production.json', 'compose.local-identity.json', 'compose.cloudflare.json'):
        walk(json.loads((ROOT/'deploy'/name).read_text()))
    for name in re.findall(r'\{\$([A-Z0-9_]+)\}', (ROOT/'deploy/Caddyfile.cloudflare').read_text()):
        found[name] = True
    return found


def web_inputs():
    if git(ROOT, 'status', '--porcelain', '--', 'apps/web'):
        raise CheckFailed('web_source_dirty')
    return sha256_text(git(ROOT, 'ls-tree', '-r', 'HEAD', '--', 'apps/web'))


def build_web():
    """Reuse the web build while apps/web's committed tree is unchanged."""
    key, marker = web_inputs(), RUNTIME/'web.inputs'
    if (RUNTIME/'web/index.html').is_file() and marker.is_file() and marker.read_text().strip() == key:
        return False
    lis.web()
    marker.write_text(key + '\n')
    return True


def managed(config, state, images):
    """Server path -> non-secret bytes owned by configure. Vault and CA outputs are never included."""
    java = Path(config['build']['java_workspace'])
    files = {
        f'{SERVER_REPO}/deploy/install-secrets.sh': ((ROOT/'deploy/install-secrets.sh').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.production.json': ((ROOT/'deploy/compose.production.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.local-identity.json': ((ROOT/'deploy/compose.local-identity.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.cloudflare.json': ((ROOT/'deploy/compose.cloudflare.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/vault_secrets.sh': ((ROOT/'scripts/deploy/vault_secrets.sh').read_bytes(), 0, 0o755),
        f'{SERVER_REPO}/deploy/internal_ca.sh': ((ROOT/'scripts/deploy/internal_ca.sh').read_bytes(), 0, 0o755),
        f'{SERVER_REPO}/Deployment/identity-service.yml': (subprocess.run(
            ['git', '-C', str(java/'Deployment'), 'show', json.loads(JAVA_PINS.read_text())['Deployment'] + ':identity-service.yml'],
            capture_output=True, check=True).stdout, 0, 0o644),
        f'{SERVER_RUNTIME}/Caddyfile': ((ROOT/'deploy/Caddyfile.cloudflare').read_bytes(), 0, 0o644),
        f'{SERVER_RUNTIME}/compose.env': (environment(state, config, images).encode(), 0, 0o600),
        f'{SERVER_RUNTIME}/private/java-adapter.json': (adapter(state, config).encode(), 0, 0o600),
    }
    web = RUNTIME/'web'
    for file in sorted(web.rglob('*')):
        if file.is_file():
            files[f'{SERVER_RUNTIME}/web/{file.relative_to(web)}'] = (file.read_bytes(), 0, 0o644)
    return files


# Trees this phase replaces wholesale (stale files removed); single files are written in place.
MANAGED_TREES = (f'{SERVER_REPO}/deploy', f'{SERVER_REPO}/Deployment', f'{SERVER_RUNTIME}/web')
MANAGED_FILES = (f'{SERVER_RUNTIME}/Caddyfile', f'{SERVER_RUNTIME}/compose.env', f'{SERVER_RUNTIME}/private/java-adapter.json')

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


def place(target, files):
    """Send every managed file in one tar with exact owners and modes, then swap each managed tree in whole."""
    import io
    import tarfile
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w') as archive:
        for path, (data, owner, mode) in sorted(files.items()):
            info = tarfile.TarInfo(path.lstrip('/'))
            info.size, info.uid, info.gid, info.mode, info.mtime = len(data), owner, owner, mode, 0
            archive.addfile(info, io.BytesIO(data))
    trees = ' '.join(MANAGED_TREES)
    script = f"""set -euo pipefail
stage="$(mktemp -d {SERVER_ROOT}/.stage-XXXXXX)"; chmod 0700 "$stage"; trap 'rm -rf "$stage"' EXIT
tar -x --same-owner --numeric-owner -p -C "$stage" -f -
for t in {trees}; do
  rm -rf "$t.new"; install -d -m 0755 "$(dirname "$t")"
  if [ -d "$stage$t" ]; then mv "$stage$t" "$t.new"; else mkdir "$t.new"; fi
  chmod --reference="$t" "$t.new" 2>/dev/null || true
  rm -rf "$t.old"; [ -e "$t" ] && mv "$t" "$t.old"; mv "$t.new" "$t"; rm -rf "$t.old"
done
chmod 0700 {SERVER_RUNTIME}/private
for f in {' '.join(MANAGED_FILES)}; do mv -f "$stage$f" "$f"; done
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
    }
    return results, differ


def stat_mode(target, path):
    return remote.run(target, f'stat -c %a:%u {path}', 'stack_configure', 'stat', root=True).strip()


def configure(config, target, images):
    rebuilt = build_web()
    files = managed(config, None, images)
    differ = differences(expected_listing(files), remote_listing(target))
    sent = place(target, files) if differ else 0
    return dict(web_rebuilt=rebuilt, paths_changed=len(differ), bytes_sent=sent)


# ---------------------------------------------------------------- Phase 5: rollout, access and verification
PROJECT = 'maps-staging'
COMPOSE = (f'docker compose --project-name {PROJECT} --env-file {SERVER_RUNTIME}/compose.env '
           f'--env-file {SERVER_RUNTIME}/private/secrets.env '
           f'-f {SERVER_REPO}/deploy/compose.production.json -f {SERVER_REPO}/deploy/compose.local-identity.json '
           f'-f {SERVER_REPO}/deploy/compose.cloudflare.json')
TOOLS = f'{SERVER_RUNTIME}/tools'
CADDY_ROOT = RUNTIME/'caddy-root.pem'
SYNTHETIC_PHONE = re.compile(r'9000[0-9]{6}')
CLOSED_PATHS = ('/healthz', '/readyz', '/metrics', '/actuator', '/actuator/health', '/maps-service/x')
SERVER_PORTS = (80, 443, 5432, 6379, 8080, 8081, 8443, 8446, 8780, 9443)


UP_SCRIPT = """set -euo pipefail
C="__COMPOSE__"
# Compose recreates a container only when its compose definition changes, never when a file it mounts changes. On
# 1 December a reconfigured java-adapter.json (new public origin) left the running edge on the old one, and every
# sign-in was refused. So: any change to the placed private files or compose.env since the last applied rollout
# recreates every service.
generation=$( (cd __RUNTIME__ && find private compose.env -type f -print0 | sort -z | xargs -0 sha256sum
               ls -lnR private compose.env | awk '{print $1, $3, $NF}') | sha256sum | cut -c1-64)
applied=$(cat __RUNTIME__/applied-generation 2>/dev/null || true)
R=""; [ "$generation" = "$applied" ] || R="--force-recreate"
# Every image comes from OCIR by digest (Phase 6); nothing is built or loaded here. maps-db comes out of the pinned tools
# image instead of being built on a laptop.
$C pull --quiet
docker pull --quiet '__TOOLS_IMAGE__' >/dev/null
tool=$(docker create '__TOOLS_IMAGE__')
install -d -m 0700 __TOOLS__
docker cp "$tool:/maps-db" __TOOLS__/maps-db.tmp && docker rm "$tool" >/dev/null
chmod 0700 __TOOLS__/maps-db.tmp && mv __TOOLS__/maps-db.tmp __TOOLS__/maps-db
$C up --detach --pull never --wait --wait-timeout 240 $R database
operator="postgres://maps_bootstrap:$(cat __RUNTIME__/private/database_password)@127.0.0.1:5432/maps?sslmode=disable"
printf '%s' "$operator" | $C exec -T database sh -c 'umask 077; cat > /tmp/operator-dsn'
unset operator
$C cp __TOOLS__/maps-db database:/tmp/maps-db >/dev/null
trap '$C exec -T database rm -f /tmp/maps-db /tmp/operator-dsn >/dev/null 2>&1 || true' EXIT
for action in bootstrap migrate; do $C exec -T database /tmp/maps-db --dsn-file /tmp/operator-dsn --local-insecure $action >/dev/null; done
relay=$(cat __RUNTIME__/private/relay_password)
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
$C up --detach --pull never --wait --wait-timeout 240 $R identity-database identity-cache
identity_password=$(cat __RUNTIME__/private/identity_db_password)
$C exec -T identity-database psql -X -q -v ON_ERROR_STOP=1 -U identity_local -d identity_db >/dev/null <<SQL
ALTER ROLE identity_local PASSWORD '$identity_password';
SQL
unset identity_password
$C up --detach --pull never --wait --wait-timeout 300 --no-deps $R $($C config --services | grep -vx database)
printf '%s\n' "$generation" > __RUNTIME__/applied-generation
echo "recreated=${R:+1}"
"""


def up_script(tools_image):
    """Database first; bootstrap and migrate (both idempotent, so every deploy applies new migrations); the relay login
    reads its Vault-managed password on the VM; then every service waits for health. Secrets never enter process argv."""
    return UP_SCRIPT.replace('__COMPOSE__', COMPOSE).replace('__TOOLS__', TOOLS).replace('__RUNTIME__', SERVER_RUNTIME).replace('__TOOLS_IMAGE__', tools_image)


def diagnostics(target, label):
    """First-failure evidence: container states and bounded log tails. Stays in gitignored evidence/."""
    out = ROOT/'evidence/deploy/oracle-staging/stack'/f'{stamp()}-{label}'
    out.mkdir(parents=True, exist_ok=True)
    try:
        text = remote.run(target, f'{COMPOSE} ps -a --format json; for s in $({COMPOSE} config --services); do '
                                  f'echo "=== $s"; {COMPOSE} logs --no-color --tail 80 "$s" 2>&1; done', 'stack_up', 'diagnostics',
                          timeout=120, root=True)
    except remote.RemoteError as failure:
        text = f'diagnostics unavailable: {failure.kind}'
    (out/'diagnostics.txt').write_text(text)
    return out.relative_to(ROOT)


def maintain_secrets(config, target, check=False):
    """Fetch Vault values and maintain VM-local certificates; checks return only names and safe metadata."""
    identifiers = {name: target.get(name) for name in ('maps_vault_ocid', 'maps_compartment_ocid', 'maps_key_ocid')}
    if not all(identifiers.values()):
        raise CheckFailed('vault_identifiers_missing')
    script = f'''set -euo pipefail
export MAPS_VAULT_OCID={identifiers['maps_vault_ocid']}
export MAPS_COMPARTMENT_OCID={identifiers['maps_compartment_ocid']}
export MAPS_KEY_OCID={identifiers['maps_key_ocid']}
if [ {str(check).lower()} = false ]; then
  {SERVER_REPO}/deploy/vault_secrets.sh {SERVER_RUNTIME}/private
  {SERVER_REPO}/deploy/internal_ca.sh {SERVER_RUNTIME}/private {config['certificate_days']} {config['certificate_renew_days']}
fi
for file in store_password relay_password identity_db_password hmac_secret auction_secret client_key_secret relay-aes-key security-journal-key relay-dsn secrets.env; do
  [ -s {SERVER_RUNTIME}/private/$file ] && [ "$(stat -c %a:%u {SERVER_RUNTIME}/private/$file)" = 600:0 ] || {{ echo "bad_secret:$file"; exit 2; }}
done
[ -s {SERVER_RUNTIME}/private/database_password ] && [ "$(stat -c %a:%u {SERVER_RUNTIME}/private/database_password)" = 400:999 ] || {{ echo bad_secret:database_password; exit 2; }}
[ "$(stat -c %a:%u {SERVER_RUNTIME}/private/ca/key.pem)" = 400:0 ] || {{ echo bad_secret:ca_key; exit 2; }}
digest=$(sha256sum {SERVER_RUNTIME}/private/ca/key.pem | cut -d' ' -f1)
count=$(find / -xdev -type f -size 2k -exec sha256sum {{}} + 2>/dev/null | awk -v d="$digest" '$1 == d {{n++}} END {{print n+0}}')
[ "$count" = 1 ] || {{ echo ca_key_not_unique; exit 2; }}
echo secrets_ok
'''
    result = remote.run(target, script, 'stack_secrets', 'check' if check else 'fetch', timeout=300, root=True)
    if check and any('PRIVATE KEY-----' in path.read_text(errors='ignore') for path in RUNTIME.rglob('*') if path.is_file()):
        raise CheckFailed('mac_private_keys_remain')
    return result


def up(config, target, images):
    maintain_secrets(config, target)
    found, failures = pins.load()
    if failures:
        raise CheckFailed('; '.join(failures))
    try:
        output = remote.run(target, up_script(pins.reference('tools', found['tools'])), 'stack_up', 'compose_up', timeout=900, root=True)
    except remote.RemoteError:
        print(f'diagnostics: {diagnostics(target, "up-failure")}', file=sys.stderr)
        raise
    if config['access_mode'] == 'tunnel':
        fetch_caddy_root(target)
    return dict(recreated='recreated=1' in output)


def fetch_caddy_root(target):
    pem = remote.run(target, f'{COMPOSE} exec -T proxy cat /data/caddy/pki/authorities/local/root.crt', 'stack_up', 'caddy_root', root=True)
    if '-----BEGIN CERTIFICATE-----' not in pem:
        raise CheckFailed('caddy_root_missing')
    CADDY_ROOT.write_text(pem)


STATUS_FORMAT = ('{{index .Config.Labels "com.docker.compose.service"}} {{.State.Status}} '
                 '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} {{.State.ExitCode}} {{.RestartCount}}')


IMAGE_FORMAT = '{{index .Config.Labels "com.docker.compose.service"}} {{.Image}}'


def service_variables():
    """compose service -> the image variable it runs (the local-identity overlay inherits production's image)."""
    found = {}
    for name in ('compose.production.json', 'compose.local-identity.json'):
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
    """service -> dict(state, health, exit_code, restarts) from docker inspect of the project's containers."""
    script = f"for id in $({COMPOSE} ps -a -q); do docker inspect --format '{STATUS_FORMAT}' $id; done"
    return parse_services(remote.run(target, script, 'stack_status', 'inspect', root=True))


def parse_services(text):
    found = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 5:
            name, status, health, code, restarts = parts
            found[name] = dict(state=status, health=health, exit_code=int(code), restarts=int(restarts))
    return found


def expected_services():
    """Every service of both compose files outside the map-data profile."""
    names = set()
    for name in ('compose.production.json', 'compose.local-identity.json'):
        for service, spec in json.loads((ROOT/'deploy'/name).read_text())['services'].items():
            if 'map-data' not in (spec.get('profiles') or []):
                names.add(service)
    return names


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
    return results


def otp_for(target, phone):
    if not SYNTHETIC_PHONE.fullmatch(phone or ''):
        raise ValueError('synthetic phone (9000xxxxxx) required')
    return remote.run(target, f'{COMPOSE} exec -T identity-cache redis-cli --raw GET OTP:{phone}:LOGIN', 'stack_otp', 'read',
                      root=True).strip()


def tunnel_argv(target, config):
    port = config['tunnel_port']
    ssh = remote.ssh_argv(target)
    return [*ssh[:-1], '-N', '-o', 'ExitOnForwardFailure=yes', '-L', f'{port}:127.0.0.1:{port}', ssh[-1]]


def https(path, config, method='GET', headers=None):
    """One request through the tunnel to the proxy, verified against the proxy's own root certificate."""
    import http.client
    import ssl
    context = ssl.create_default_context(cafile=str(CADDY_ROOT))
    connection = http.client.HTTPSConnection('localhost', config['tunnel_port'], context=context, timeout=10)
    started = time.monotonic()
    try:
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        return response.status, (response.getheader('Content-Type') or ''), response.read(1 << 20)
    except (OSError, http.client.HTTPException) as failure:
        # A stopped or hung service is a failed check with a receipt, not a crash. Status 0 never passes any check.
        kind = 'timeout' if isinstance(failure, TimeoutError) else 'tls' if isinstance(failure, ssl.SSLError) else 'connection'
        remote.log('stack_verify', 'https', secrets.token_hex(8), started, kind)
        return 0, '', b''
    finally:
        connection.close()


def exposure(target, config):
    """Direct connections from this Mac must fail. Tunnel mode allows no public bindings; HTTPS mode allows exactly
    the required public 80/443 bindings, which the OCI and host firewalls restrict to Cloudflare."""
    import socket
    opened = []
    for port in SERVER_PORTS:
        try:
            with socket.create_connection((target['host'], port), timeout=4):
                opened.append(port)
        except OSError:
            pass
    bindings = remote.run(target, 'docker ps --format "{{.Ports}}"', 'stack_verify', 'bindings', root=True)
    public = [b for b in bindings.replace(',', ' ').split() if '->' in b and not b.startswith(('127.0.0.1:', '[::1]:'))]
    if config.get('access_mode') == 'https':
        allowed = [b for b in public if re.match(r'^(?:0\.0\.0\.0|\[::\]):(?:80|443)->', b)]
        ports = {re.match(r'^(?:0\.0\.0\.0|\[::\]):(80|443)->', b).group(1) for b in allowed}
        closed = not opened and len(allowed) == len(public) and ports == {'80', '443'}
    else:
        closed = not opened and not public
    return closed, opened, public


def verify(config, target):
    sys.path.insert(0, str(ROOT/'scripts/dev'))
    from local_identity_client import LocalIdentityClient
    import http.client
    import secrets as random
    results = {}
    status, kind, body = https('/api/v1/maps-session/session', config)
    session = json.loads(body) if status == 200 else {}
    results['session'] = status == 200 and 'application/json' in kind and session.get('available') is True \
        and session.get('authenticated') is False
    phone = '9000' + str(random.randbelow(1_000_000)).zfill(6)
    client = LocalIdentityClient(cafile=CADDY_ROOT, otp=lambda number: otp_for(target, number), origin=origin(config))
    try:
        results['sign_in'] = bool(client.login(phone))
        signed_in = dict(client.cookies)
        client.logout()
        shapes = []
        for cookies in (signed_in, {name: random.token_urlsafe(24) for name in signed_in}):
            probe = LocalIdentityClient(cafile=CADDY_ROOT, otp=None, origin=origin(config))
            probe.cookies = cookies
            shapes.append({k: v for k, v in probe.session().items() if k != 'csrf'})
        results['revoked_like_unknown'] = shapes[0] == shapes[1] and shapes[0].get('authenticated') is False
    except (RuntimeError, OSError, http.client.HTTPException):
        results.setdefault('sign_in', False)
        results.setdefault('revoked_like_unknown', False)
    for path in CLOSED_PATHS:
        code, kind, _ = https(path, config)
        results[f'closed:{path}'] = code == 404 and 'text/html' not in kind
    code, kind, _ = https('/api/does-not-exist', config)
    results['unknown_api_not_html'] = 'text/html' not in kind
    code, kind, page = https('/', config)
    results['web_index'] = code == 200 and 'text/html' in kind
    assets = sorted(set(re.findall(rb'(?:src|href)="(/assets/[^"]+)"', page)))
    mime = {'.js': 'javascript', '.css': 'text/css'}
    asset_ok = bool(assets)
    for asset in assets:
        code, kind, _ = https(asset.decode(), config)
        expected = mime.get(Path(asset.decode()).suffix)
        asset_ok = asset_ok and code == 200 and (expected is None or expected in kind)
    results['web_assets'] = asset_ok
    closed, opened, public = exposure(target, config)
    results['exposure'] = closed
    return results, dict(opened_ports=opened, public_bindings=public, assets=len(assets))


def verify_through_tunnel(config, target):
    """Always through a tunnel this run opens and closes. An existing listener on the port is never trusted: on
    1 December an old local stack held 8443 and the first verify spoke to it (its TLS check failed, as it should)."""
    import socket

    def listening():
        try:
            socket.create_connection(('127.0.0.1', config['tunnel_port']), timeout=1).close()
            return True
        except OSError:
            return False
    if listening():
        raise CheckFailed(f"tunnel_port_in_use: something on this Mac already listens on {config['tunnel_port']}; "
                          'close it (or a running `stack.py tunnel`) and retry')
    tunnel = subprocess.Popen(tunnel_argv(target, config), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            if listening():
                break
            time.sleep(0.5)
        fetch_caddy_root(target)
        return verify(config, target)
    finally:
        tunnel.terminate()
        tunnel.wait(timeout=10)


def public_verify(config, target, origin_url):
    """Verify through Cloudflare's public hostname, never through a raw address or an operator tunnel."""
    import http.client
    import ssl
    import urllib.parse
    parsed = urllib.parse.urlparse(origin_url)
    if parsed.scheme != 'https' or parsed.netloc != config.get('public_hostname') or parsed.path:
        raise CheckFailed('origin_must_be_the_configured_https_hostname')
    host = parsed.netloc
    context = ssl.create_default_context()
    results = {}

    def request(path, https=True):
        connection = (http.client.HTTPSConnection(host, 443, context=context, timeout=20) if https
                      else http.client.HTTPConnection(host, 80, timeout=20))
        try:
            connection.request('GET', path)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read(1 << 20)
        finally:
            connection.close()

    try:
        status, headers, body = request('/api/v1/maps-session/session')
        results['tls_edge'] = status == 200
        session = json.loads(body) if status == 200 else {}
        results['session'] = status == 200 and session.get('available') is True
        cache = str(headers.get('cf-cache-status', '')).upper()
        _, second_headers, _ = request('/api/v1/maps-session/session')
        second_cache = str(second_headers.get('cf-cache-status', '')).upper()
        results['private_not_cached'] = cache in ('BYPASS', 'DYNAMIC') and second_cache in ('BYPASS', 'DYNAMIC')
        for path in CLOSED_PATHS:
            code, kind, _ = request(path)
            results[f'closed:{path}'] = code == 404 and 'text/html' not in str(kind.get('Content-Type', ''))
        code, kind, _ = request('/api/does-not-exist')
        results['unknown_api_not_html'] = 'text/html' not in str(kind.get('Content-Type', ''))
        code, kind, page = request('/')
        results['web_index'] = code == 200 and 'text/html' in str(kind.get('Content-Type', ''))
        assets = sorted(set(re.findall(rb'(?:src|href)="(/assets/[^"]+)"', page)))
        mime = {'.js': 'javascript', '.css': 'text/css'}
        results['web_assets'] = bool(assets)
        for asset in assets:
            code, headers, _ = request(asset.decode())
            expected = mime.get(Path(asset.decode()).suffix)
            results['web_assets'] = results['web_assets'] and code == 200 and (
                expected is None or expected in str(headers.get('Content-Type', '')))
        code, headers, _ = request('/', https=False)
        results['http_redirect'] = code in (301, 308) and headers.get('Location') == f'https://{host}/'
    except (OSError, ValueError, http.client.HTTPException):
        for name in ('tls_edge', 'session', 'private_not_cached', 'unknown_api_not_html', 'web_index', 'web_assets', 'http_redirect'):
            results.setdefault(name, False)
        for path in CLOSED_PATHS:
            results.setdefault(f'closed:{path}', False)
    certificate = remote.run(target, "printf '' | openssl s_client -connect 127.0.0.1:443 -servername maps.labouffe.in 2>/dev/null | "
                                     "openssl x509 -noout -issuer -ext subjectAltName", 'stack_verify', 'origin_certificate', root=True)
    results['origin_strict'] = 'cloudflare' in certificate.lower() and 'DNS:maps.labouffe.in' in certificate
    closed, _, _ = exposure(target, config)
    results['origin_closed'] = closed
    return results


def pins_digest():
    """One hash over every pin file, so a receipt names the exact images it ran against."""
    return sha256_text(''.join(f'{p.name}\n{p.read_text()}' for p in sorted(pins.PINS.glob('*.env'))))


def receipt(kind, payload):
    folder = {'configure': 'config', 'up': 'stack', 'verify': 'stack'}.get(kind, 'images')
    out = ROOT/'evidence/deploy/oracle-staging'/folder/f'{stamp()}-{kind}.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(schema_version=1, kind=kind, pins_sha256=pins_digest(), **payload), indent=2) + '\n')
    return out.relative_to(ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['configure', 'up', 'down', 'status', 'images', 'otp', 'tunnel', 'verify', 'secrets'])
    parser.add_argument('--phone', help='otp: the synthetic number exactly as submitted (9000xxxxxx)')
    parser.add_argument('--origin', help='verify through this exact configured public HTTPS origin')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--expect-noop', action='store_true')
    args = parser.parse_args()
    config = load_config()
    lis.RUNTIME = RUNTIME  # where the imported builders write their failure log
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        try:
            images = pins.compose_images()
        except pins.PinError as failure:
            print(f'pins: {failure}', file=sys.stderr)
            return 1
        target = remote.load_target()
        if args.action == 'secrets':
            print(maintain_secrets(config, target, check=args.check).strip())
            return 0
        if args.action == 'up':
            outcome = up(config, target, images)
            results = status_checks(services(target))
            print(json.dumps(outcome))
            print(receipt('up', dict(**outcome, checks=results)))
        elif args.action == 'status':
            results = status_checks(services(target))
        elif args.action == 'images':
            results = image_checks(running_images(target), images)
            print(receipt('images', dict(checks=results)))
        elif args.action == 'down':
            remote.run(target, f'{COMPOSE} down --remove-orphans', 'stack_down', 'compose_down', timeout=300, root=True)
            print('stopped; volumes (databases, proxy certificates) kept')
            return 0
        elif args.action == 'otp':
            print(otp_for(target, args.phone) or 'no current code for that number; request one first')
            return 0
        elif args.action == 'tunnel':
            print(f"open https://localhost:{config['tunnel_port']} — keep this running; Ctrl-C closes the tunnel", flush=True)
            return subprocess.run(tunnel_argv(target, config)).returncode
        elif args.action == 'verify':
            if args.origin:
                results = public_verify(config, target, args.origin)
                print(receipt('verify', dict(checks=results, public_origin=args.origin)))
            else:
                results, detail = verify_through_tunnel(config, target)
                print(receipt('verify', dict(checks=results, **detail)))
        elif args.action == 'configure':
            if args.expect_noop:
                differ = differences(expected_listing(managed(config, None, images)), remote_listing(target))
                print(json.dumps(dict(would_change=differ)))
                return 1 if differ else 0
            if not args.check:
                outcome = configure(config, target, images)
                print(json.dumps(outcome))
                print(receipt('configure', outcome))
            results, differ = configure_checks(config, target, images)
            for path in differ:
                print(f'differs: {path}')
    except CheckFailed as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 2
    except remote.RemoteError as failure:
        print(f'stack failed: {failure.kind}', file=sys.stderr)
        return 1
    for name in sorted(results):
        print(f"{'ok  ' if results[name] else 'FAIL'} {name}")
    return 0 if all(results.values()) else 2


if __name__ == '__main__':
    sys.exit(main())
