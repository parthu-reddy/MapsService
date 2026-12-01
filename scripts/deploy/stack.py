#!/usr/bin/env python3
"""Build the Maps stack's images on this Mac and send to the deployment target only what it lacks.

  python3 scripts/deploy/stack.py build                # build or reuse every image; writes .tools/deploy/<t>/images.json
  python3 scripts/deploy/stack.py push                 # send/pull only images missing on the target; writes a receipt
  python3 scripts/deploy/stack.py push --check         # read-only: every image present, right ID and platform, pins hold
  python3 scripts/deploy/stack.py push --expect-noop   # exit 1 if a push would send or pull anything

Image builders are imported from scripts/dev/local_identity_stack.py, which proves these deploy files locally (CP-045);
nine receipts pin that file's bytes, so it is reused, not edited. Exit codes: 0 ok, 2 a check failed (named), 1 error.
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


def certificates(config, password):
    """The same CA, SANs and extensions as scripts/dev/local_identity_stack.certificates, with the configured validity
    (that helper hard-codes 30 days for throwaway stacks and is byte-pinned by receipts)."""
    days = str(config['certificate_days'])
    ca, ca_key = PRIVATE/'ca.pem', PRIVATE/'ca-key.pem'
    openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', ca_key, '-subj', '/CN=maps-staging-ca', '-days', days,
            '-sha256', '-addext', 'basicConstraints=critical,CA:TRUE', '-addext', 'keyUsage=critical,keyCertSign,cRLSign',
            '-addext', 'subjectKeyIdentifier=hash', '-out', ca)
    for name in ('identity-ca', 'gateway-ca', 'edge-ca', 'database-ca'):
        (PRIVATE/f'{name}.pem').write_bytes(ca.read_bytes())

    def leaf(name, san):
        key, cert, ext = PRIVATE/f'{name}-key.pem', PRIVATE/f'{name}.pem', PRIVATE/f'{name}.ext'
        ext.write_text('basicConstraints=critical,CA:FALSE\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n'
                       f'subjectAltName={san}\nextendedKeyUsage=serverAuth,clientAuth\nkeyUsage=critical,digitalSignature\n')
        openssl('req', '-new', '-newkey', 'rsa:2048', '-nodes', '-keyout', key, '-subj', f'/CN={name}', '-out', PRIVATE/f'{name}.csr')
        openssl('x509', '-req', '-in', PRIVATE/f'{name}.csr', '-CA', ca, '-CAkey', ca_key, '-CAcreateserial', '-days', days,
                '-sha256', '-extfile', ext, '-out', cert)
        return key, cert
    for name, san in LEAVES.items():
        leaf(name, san)
    for name, san in STORES.items():
        key, cert = leaf(name, san)
        openssl('pkcs12', '-export', '-inkey', key, '-in', cert, '-certfile', ca, '-name', name, '-out', PRIVATE/f'{name}.p12',
                '-passout', f'pass:{password}', '-keypbe', 'AES-256-CBC', '-certpbe', 'AES-256-CBC', '-macalg', 'sha256')
    trust = PRIVATE/'identity-trust.p12'
    trust.unlink(missing_ok=True)
    subprocess.run([str(Path(config['build']['java_home'])/'bin/keytool'), '-importcert', '-noprompt', '-alias', 'maps-staging-ca',
                    '-file', str(ca), '-storetype', 'PKCS12', '-keystore', str(trust), '-storepass', password],
                   check=True, capture_output=True)
    openssl('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', PRIVATE/'identity-signing-key.pem')
    openssl('pkey', '-in', PRIVATE/'identity-signing-key.pem', '-pubout', '-out', PRIVATE/'identity-verify-key.pem')


def origin(config):
    if config['access_mode'] == 'tunnel':
        return f"https://localhost:{config['tunnel_port']}"
    raise CheckFailed('https_mode_needs_H5')  # Phase 5 adds the hostname origin after the user's decision


def secrets_state(config):
    """Generate every secret once; afterwards always reuse. Returns (state, generated: bool)."""
    PRIVATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    PRIVATE.chmod(0o700)
    if STATE.is_file():
        return json.loads(STATE.read_text()), False
    import secrets as random
    state = {name: random.token_hex(32) for name in SECRET_NAMES}
    for path, data in (('relay-aes-key', __import__('base64').urlsafe_b64encode(random.token_bytes(32)).decode().rstrip('=')),
                       ('security-journal-key', random.token_bytes(32))):
        target = PRIVATE/path
        target.write_bytes(data if isinstance(data, bytes) else data.encode())
    certificates(config, state['store_password'])
    state['certificates_generated_utc'] = stamp()
    STATE.write_text(json.dumps(state, indent=2) + '\n')
    for file in PRIVATE.iterdir():
        file.chmod(0o600)
    return state, True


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
    values = dict(
        MAPS_REPO_ROOT=SERVER_REPO, MAPS_RUNTIME_DIR=SERVER_RUNTIME, MAPS_PUBLIC_HOST='localhost', MAPS_PUBLIC_ORIGIN=origin(config),
        MAPS_PROXY_HTTPS_BIND=f"127.0.0.1:{config['tunnel_port']}", MAPS_PROXY_HTTP_BIND=f"127.0.0.1:{config['http_loopback_port']}",
        **refs,
        MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD=state['store_password'], MAPS_LOCAL_STORE_PASSWORD=state['store_password'],
        MAPS_GATEWAY_CLIENT_KEY_SECRET=state['client_key_secret'], MAPS_LOCAL_IDENTITY_PORT=str(config['identity_loopback_port']),
        MAPS_LOCAL_IDENTITY_SETTINGS=f'{SERVER_REPO}/Deployment/identity-service.yml', MAPS_LOCAL_IDENTITY_AUTHORITY=AUTHORITY,
        MAPS_LOCAL_IDENTITY_AUDIENCE=AUDIENCE, MAPS_LOCAL_IDENTITY_DB_PASSWORD=state['identity_db_password'],
        MAPS_LOCAL_IDENTITY_HMAC_SECRET=state['hmac_secret'], MAPS_LOCAL_AUCTION_TOKEN_SECRET=state['auction_secret'],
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
    for name in ('compose.production.json', 'compose.local-identity.json'):
        walk(json.loads((ROOT/'deploy'/name).read_text()))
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
    """Server path -> (bytes, owner uid, mode) for every file this phase owns on the server."""
    java = Path(config['build']['java_workspace'])
    files = {
        f'{SERVER_REPO}/deploy/install-secrets.sh': ((ROOT/'deploy/install-secrets.sh').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.production.json': ((ROOT/'deploy/compose.production.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/deploy/compose.local-identity.json': ((ROOT/'deploy/compose.local-identity.json').read_bytes(), 0, 0o644),
        f'{SERVER_REPO}/Deployment/identity-service.yml': (subprocess.run(
            ['git', '-C', str(java/'Deployment'), 'show', json.loads(JAVA_PINS.read_text())['Deployment'] + ':identity-service.yml'],
            capture_output=True, check=True).stdout, 0, 0o644),
        f'{SERVER_RUNTIME}/Caddyfile': ((ROOT/'deploy/Caddyfile.production.example').read_bytes(), 0, 0o644),
        f'{SERVER_RUNTIME}/compose.env': (environment(state, config, images).encode(), 0, 0o600),
        f'{SERVER_RUNTIME}/private/java-adapter.json': (adapter(state, config).encode(), 0, 0o600),
        f'{SERVER_RUNTIME}/private/database_password': (state['database_password'].encode(), 999, 0o400),
        f'{SERVER_RUNTIME}/private/relay-dsn': (
            f"postgres://relay_runtime:{state['relay_password']}@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem".encode(), 0, 0o600),
    }
    for name in SENT_PRIVATE:
        path = f'{SERVER_RUNTIME}/private/{name}'
        if path not in files:
            owner, mode = PRIVATE_OWNER.get(name, (0, 0o600))
            files[path] = ((PRIVATE/name).read_bytes(), owner, mode)
    web = RUNTIME/'web'
    for file in sorted(web.rglob('*')):
        if file.is_file():
            files[f'{SERVER_RUNTIME}/web/{file.relative_to(web)}'] = (file.read_bytes(), 0, 0o644)
    return files


# Trees this phase replaces wholesale (stale files removed); single files are written in place.
MANAGED_TREES = (f'{SERVER_REPO}/deploy', f'{SERVER_REPO}/Deployment', f'{SERVER_RUNTIME}/private', f'{SERVER_RUNTIME}/web')
MANAGED_FILES = (f'{SERVER_RUNTIME}/Caddyfile', f'{SERVER_RUNTIME}/compose.env')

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


def certificate_days_left(path):
    out = subprocess.run(['openssl', 'x509', '-enddate', '-noout', '-in', str(path)], capture_output=True, text=True, check=True).stdout
    end = datetime.datetime.strptime(out.strip().split('=', 1)[1], '%b %d %H:%M:%S %Y %Z').replace(tzinfo=datetime.timezone.utc)
    return (end - datetime.datetime.now(datetime.timezone.utc)).days


def configure_checks(config, target, images):
    state = json.loads(STATE.read_text())
    files = managed(config, state, images)
    actual = remote_listing(target)
    differ = differences(expected_listing(files), actual)
    env = dict(line.split('=', 1) for line in files[f'{SERVER_RUNTIME}/compose.env'][0].decode().splitlines())
    required = required_variables()
    results = {
        'server_matches': not differ,
        # every required variable is non-empty, and compose.env names nothing compose does not read (catches typos)
        'compose_variables': all(env.get(name) for name, needed in required.items() if needed) and not set(env) - set(required),
        'private_dir_mode': stat_mode(target, f'{SERVER_RUNTIME}/private') == '700:0',
        'ca_key_not_sent': not any(p.endswith(('ca-key.pem', '.csr', '.ext', 'state.json')) for p in actual),
        'local_ignored': all(subprocess.run(['git', 'check-ignore', '-q', str(f)], cwd=ROOT).returncode == 0
                             for f in PRIVATE.iterdir()),
        'caddyfile_identical': files[f'{SERVER_RUNTIME}/Caddyfile'][0] == (ROOT/'deploy/Caddyfile.production.example').read_bytes(),
    }
    ca = PRIVATE/'ca.pem'
    for name in (*LEAVES, *STORES):
        verified = subprocess.run(['openssl', 'verify', '-CAfile', str(ca), str(PRIVATE/f'{name}.pem')], capture_output=True).returncode == 0
        results[f'certificate:{name}'] = verified and certificate_days_left(PRIVATE/f'{name}.pem') > config['certificate_renew_days']
    return results, differ


def stat_mode(target, path):
    return remote.run(target, f'stat -c %a:%u {path}', 'stack_configure', 'stat', root=True).strip()


def configure(config, target, images):
    state, generated = secrets_state(config)
    rebuilt = build_web()
    files = managed(config, state, images)
    differ = differences(expected_listing(files), remote_listing(target))
    sent = place(target, files) if differ else 0
    return dict(secrets_generated=generated, web_rebuilt=rebuilt, paths_changed=len(differ), bytes_sent=sent)


def rotate_certificates(config):
    """Replace the CA and every certificate; secrets and passwords are kept. `configure` then sends them."""
    state = json.loads(STATE.read_text())
    certificates(config, state['store_password'])
    state['certificates_generated_utc'] = stamp()
    STATE.write_text(json.dumps(state, indent=2) + '\n')
    for file in PRIVATE.iterdir():
        file.chmod(0o600)


# ---------------------------------------------------------------- Phase 5: rollout, access and verification
PROJECT = 'maps-staging'
COMPOSE = (f'docker compose --project-name {PROJECT} --env-file {SERVER_RUNTIME}/compose.env '
           f'-f {SERVER_REPO}/deploy/compose.production.json -f {SERVER_REPO}/deploy/compose.local-identity.json')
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
printf '%s' '__OPERATOR__' | $C exec -T database sh -c 'umask 077; cat > /tmp/operator-dsn'
$C cp __TOOLS__/maps-db database:/tmp/maps-db >/dev/null
trap '$C exec -T database rm -f /tmp/maps-db /tmp/operator-dsn >/dev/null 2>&1 || true' EXIT
for action in bootstrap migrate; do $C exec -T database /tmp/maps-db --dsn-file /tmp/operator-dsn --local-insecure $action >/dev/null; done
$C exec -T database psql -X -q -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps >/dev/null <<'SQL'
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'relay_runtime') THEN
    CREATE ROLE relay_runtime LOGIN NOINHERIT;
  END IF;
END $$;
ALTER ROLE relay_runtime PASSWORD '__RELAY__';
GRANT maps_relay TO relay_runtime;
GRANT CONNECT ON DATABASE maps TO relay_runtime;
SQL
$C up --detach --pull never --wait --wait-timeout 300 --no-deps $R $($C config --services | grep -vx database)
printf '%s\n' "$generation" > __RUNTIME__/applied-generation
echo "recreated=${R:+1}"
"""


def up_script(state, tools_image):
    """Database first; bootstrap and migrate (both idempotent, so every deploy applies new migrations); the relay login
    created once with its password kept equal to state; then every service, waiting for health. Secrets travel on
    stdin inside this script, never in argv. State values are hex, so they need no quoting."""
    operator = f"postgres://maps_bootstrap:{state['database_password']}@127.0.0.1:5432/maps?sslmode=disable"
    return (UP_SCRIPT.replace('__COMPOSE__', COMPOSE).replace('__TOOLS__', TOOLS).replace('__RUNTIME__', SERVER_RUNTIME).replace('__TOOLS_IMAGE__', tools_image)
            .replace('__OPERATOR__', operator).replace('__RELAY__', state['relay_password']))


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


def up(config, target, images):
    state = json.loads(STATE.read_text())
    found, failures = pins.load()
    if failures:
        raise CheckFailed('; '.join(failures))
    try:
        output = remote.run(target, up_script(state, pins.reference('tools', found['tools'])), 'stack_up', 'compose_up', timeout=900, root=True)
    except remote.RemoteError:
        print(f'diagnostics: {diagnostics(target, "up-failure")}', file=sys.stderr)
        raise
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
    """From this Mac, a TCP connect to every port the stack uses must fail on the server's public address, and no
    container port may be published beyond loopback."""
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
    return not opened and not public, opened, public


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
    parser.add_argument('action', choices=['configure', 'rotate-certificates', 'up', 'down', 'status', 'images', 'otp', 'tunnel',
                                           'verify'])
    parser.add_argument('--phone', help='otp: the synthetic number exactly as submitted (9000xxxxxx)')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--expect-noop', action='store_true')
    args = parser.parse_args()
    config = load_config()
    lis.RUNTIME = RUNTIME  # where the imported builders write their failure log
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        if args.action == 'rotate-certificates':
            rotate_certificates(config)
            print('certificates replaced locally; run `stack.py configure` to send them')
            return 0
        try:
            images = pins.compose_images()
        except pins.PinError as failure:
            print(f'pins: {failure}', file=sys.stderr)
            return 1
        target = remote.load_target()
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
            results, detail = verify_through_tunnel(config, target)
            print(receipt('verify', dict(checks=results, **detail)))
        elif args.action == 'configure':
            if args.expect_noop:
                state = json.loads(STATE.read_text())
                differ = differences(expected_listing(managed(config, state, images)), remote_listing(target))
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
