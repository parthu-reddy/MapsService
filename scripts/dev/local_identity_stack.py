#!/usr/bin/env python3
"""Run the Maps server stack locally with its own disposable Java IdentityService container.

The stack is deploy/compose.production.json, the same file the Maps server uses, plus deploy/compose.local-identity.json
for what the real server reaches over the network: IdentityService, its PostgreSQL and its Redis. IdentityService runs twice from
one image, as on the Food Delivery server: `identity` answers Maps over mTLS, `identity-app` is the app's entrance, where people
get a code and Maps' page its pass (OneSignIn). It touches no shared
service or account. Every key and password is generated, kept under .tools/local-identity and removed by `down`.

  up      build from the working trees and start everything
  otp     print the current sign-in code for a phone number (nothing delivers SMS here)
  status  show the containers
  down    remove the containers, their data and the generated files
"""
import argparse
import base64
import json
import hashlib
import os
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'deploy'))
import pins  # noqa: E402
import stack_build  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/lib'))
from files import free_port
RUNTIME = ROOT/'.tools/local-identity'
PRIVATE = RUNTIME/'private'
STATE = RUNTIME/'state.json'
REVIEW_OVERLAY = RUNTIME/'compose.review.json'
# A review project (maps-review-<id>) is a second, separately owned copy of the stack; the live suite reads the same variable.
PROJECT = os.environ.get('MAPS_LIVE_COMPOSE_PROJECT', 'maps-local-identity')
if not re.fullmatch(r'maps-(?:local-identity|review-[a-z0-9]+)', PROJECT):
    raise SystemExit('MAPS_LIVE_COMPOSE_PROJECT must name an owned Maps project')
AUTHORITY, AUDIENCE = 'https://identity.local/maps', 'maps-local'
TOOL_TIMEOUT = 600
# The Java Dockerfiles name their base by a floating tag. Binding it to one digest keeps local images reproducible and
# reuses the base already in the build cache instead of fetching whatever the tag means today.
JAVA_BASE = ('--build-context', 'eclipse-temurin:21-jre-jammy=docker-image://docker.io/library/eclipse-temurin:21-jre-jammy'
             '@sha256:c49679030e6d840bd2ec87f6f0fe4bef44f788db4b80128c2b09f71563aa1a7f')


def run(*argv, cwd=ROOT, env=None, input=None, timeout=TOOL_TIMEOUT, capture=True):
    """Fails with the command's name and exit code; its output is not printed because it can contain passwords."""
    started = time.monotonic()
    result = subprocess.run([str(a) for a in argv], cwd=cwd, env={**os.environ, **(env or {})}, input=input, text=True,
                            capture_output=capture, timeout=timeout)
    if result.returncode:
        log = RUNTIME/'last-failure.log'
        if capture:
            log.write_text((result.stdout or '')+(result.stderr or ''))
        raise SystemExit(f'{Path(str(argv[0])).name} {argv[1] if len(argv) > 1 else ""} failed with exit {result.returncode} '
                         f'after {time.monotonic()-started:.0f}s; output in {log}')
    return result.stdout if capture else ''


def step(message):
    print(f'[{time.strftime("%H:%M:%S")}] {message}', flush=True)


def workspace(explicit):
    candidates = [explicit] if explicit else [*ROOT.parents, ROOT.parent/'Food Delivery.nosync']
    for candidate in candidates:
        if candidate and all((Path(candidate)/name).is_dir() for name in ('IdentityService', 'ApiGateway', 'Deployment')):
            return Path(candidate).resolve()
    raise SystemExit('no checkout holding IdentityService, ApiGateway and Deployment was found; pass --workspace')


def leaf(ca, name, san):
    """One certificate signed by the throwaway CA, usable for both server and client authentication."""
    key, cert = PRIVATE/f'{name}-key.pem', PRIVATE/f'{name}.pem'
    extensions = PRIVATE/f'{name}.ext'
    extensions.write_text(f'basicConstraints=critical,CA:FALSE\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\nsubjectAltName={san}\nextendedKeyUsage=serverAuth,clientAuth\nkeyUsage=critical,digitalSignature\n')
    run('openssl', 'req', '-new', '-newkey', 'rsa:2048', '-nodes', '-keyout', key, '-subj', f'/CN={name}', '-out', PRIVATE/f'{name}.csr')
    run('openssl', 'x509', '-req', '-in', PRIVATE/f'{name}.csr', '-CA', ca, '-CAkey', PRIVATE/'ca-key.pem', '-CAcreateserial',
        '-days', '30', '-sha256', '-extfile', extensions, '-out', cert)
    return key, cert


def certificates(java_home, password):
    ca = PRIVATE/'ca.pem'
    run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', PRIVATE/'ca-key.pem', '-subj', '/CN=maps-local-ca',
        '-days', '30', '-sha256', '-addext', 'basicConstraints=critical,CA:TRUE',
        '-addext', 'keyUsage=critical,keyCertSign,cRLSign', '-addext', 'subjectKeyIdentifier=hash', '-out', ca)
    for name in ('identity-ca', 'gateway-ca', 'edge-ca', 'database-ca'):
        shutil.copyfile(ca, PRIVATE/f'{name}.pem')
    leaf(ca, 'edge-client', 'URI:spiffe://maps.local/edge')
    leaf(ca, 'edge-server', 'DNS:edge')
    leaf(ca, 'database-server', 'DNS:database')
    def store(name, san):
        key, cert = leaf(ca, name, san)
        run('openssl', 'pkcs12', '-export', '-inkey', key, '-in', cert, '-certfile', ca, '-name', name, '-out', PRIVATE/f'{name}.p12',
            '-passout', f'pass:{password}', '-keypbe', 'AES-256-CBC', '-certpbe', 'AES-256-CBC', '-macalg', 'sha256')
    store('gateway-client', 'URI:spiffe://maps.local/gateway')
    store('identity-server', 'DNS:identity,DNS:localhost')
    run(Path(java_home)/'bin/keytool', '-importcert', '-noprompt', '-alias', 'maps-local-ca', '-file', ca, '-storetype', 'PKCS12',
        '-keystore', PRIVATE/'identity-trust.p12', '-storepass', password)
    run('openssl', 'genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:2048', '-out', PRIVATE/'identity-signing-key.pem')
    run('openssl', 'pkey', '-in', PRIVATE/'identity-signing-key.pem', '-pubout', '-out', PRIVATE/'identity-verify-key.pem')


def image_from(dockerfile, files, tag, options=()):
    """Builds in a small private context, so the image is the repository's own Dockerfile applied to these exact files."""
    with tempfile.TemporaryDirectory(prefix='maps-local-image-') as context:
        for relative, source in files.items():
            target = Path(context)/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            target.chmod(0o755)
        run('docker', 'build', '--quiet', *options, '--tag', tag, '--file', dockerfile, context)
    return run('docker', 'image', 'inspect', '--format', '{{.Id}}', tag).strip()


def java_image(repo, name, java_home, tag, jar=None):
    """The repository's own Dockerfile on its packaged jar: built here from the checkout, or `jar`, one already built."""
    step(f'building {name}')
    if jar is None:
        run('mvn', '-o', '-q', 'package', '-DskipTests', cwd=repo, env={'JAVA_HOME': str(java_home)})
        jars = [p for p in (repo/'target').glob('*-SNAPSHOT.jar')]
        if len(jars) != 1:
            raise SystemExit(f'{name}: expected one runnable jar in target, found {len(jars)}')
        jar = jars[0]
    return image_from(repo/'Dockerfile', {f'{name}/target/{jar.name}': jar}, tag, JAVA_BASE)


def go_environment():
    return {'GOTOOLCHAIN': 'local', 'GOTELEMETRY': 'off', 'GOFLAGS': '-mod=readonly', 'CGO_ENABLED': '0'}


def maps_image(go, arch, tag):
    step('building the Maps services')
    with tempfile.TemporaryDirectory(prefix='maps-local-go-') as out:
        files = {}
        for name in ('maps-edge', 'maps-spatial', 'maps-routing', 'maps-probe'):
            run(go, 'build', '-trimpath', '-o', Path(out)/name, f'./cmd/{name}', env={**go_environment(), 'GOOS': 'linux', 'GOARCH': arch})
            files[name] = Path(out)/name
        return image_from(ROOT/'deploy/Dockerfile.app', files, tag)


def web(origin=None):
    step('building the web app')
    effective={'MAPS_PUBLIC_BASE':'/'}
    if os.environ.get('VITE_MAPS_RESOURCE_OBSERVER') == 'owned-test':
        effective['VITE_MAPS_RESOURCE_OBSERVER'] = 'owned-test'
    # Release binding and fixture admission are shared with the deployment (scripts/deploy/stack_build.py).
    adapter=RUNTIME/'private/java-adapter.json'
    if (RUNTIME/'public-maps').exists() or (RUNTIME/'map-assets').exists():
        release=stack_build.check_prepared(RUNTIME,origin or json.loads(adapter.read_text())['public_origin'])
        if release:effective['VITE_PUBLIC_MAP_RELEASE']=release
    env=RUNTIME/'compose.env'
    if env.exists() and 'MAPS_TERRAIN_CONFIG=/run/maps/terrain/config.json' in env.read_text().splitlines():effective['VITE_TERRAIN_CAPABILITIES']='/terrain/capabilities.json'
    # The shared labouffe sign-in (@labouffe/ui) must be the pinned build, installed: never bundle a stale copy.
    run(sys.executable,ROOT/'scripts/dev/labouffe_ui.py','check')
    run('node_modules/.bin/vite','build','--outDir',RUNTIME/'web','--emptyOutDir',cwd=ROOT/'apps/web',env=effective)


def compose_command():
    command = ['docker', 'compose', '--project-name', PROJECT, '--env-file', RUNTIME/'compose.env',
               '--file', ROOT/'deploy/compose.production.json', '--file', ROOT/'deploy/compose.local-identity.json']
    file = RUNTIME/'compose.env'
    lines=file.read_text().splitlines() if file.is_file() else []
    for feature in ['routing','postal','discovery']:
        key='MAPS_SYNTHETIC_'+feature.upper()+'_RELEASE='
        pins=[line.split('=',1)[1] for line in lines if line.startswith(key)]
        if pins:
            pattern=r'sha256:[a-f0-9]{64}' if feature=='routing' else r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}'
            if len(pins)!=1 or re.fullmatch(pattern,pins[0]) is None:
                raise ValueError('One exact local feature pin required')
            command+=['--file',ROOT/('deploy/compose.synthetic-routing.json' if feature=='routing' else 'deploy/compose.local-'+feature+'.json')]
    analyses=[line.split('=',1)[1] for line in lines if line.startswith('MAPS_LOCAL_ANALYSES=')]
    if analyses:
        if analyses!=['synthetic-v1'] or not any(line.startswith('MAPS_SYNTHETIC_ROUTING_RELEASE=') for line in lines):
            raise ValueError('Pinned synthetic routing required for analysis workers')
        command+=['--file',ROOT/'deploy/compose.local-analyses.json']
    # What scripts/e2e/review_stack.py adds to its own project; the developer's stack never reads it.
    if PROJECT.startswith('maps-review-') and REVIEW_OVERLAY.is_file():
        command+=['--file',REVIEW_OVERLAY]
    return command


def wait_for(description, check, seconds=120):
    deadline = time.monotonic()+seconds
    while True:
        if check():
            return
        if time.monotonic() > deadline:
            raise SystemExit(f'{description} not ready after {seconds}s; see `docker compose --project-name {PROJECT} logs`')
        time.sleep(1)


def put_in_database(files, container=PROJECT+'-database-1'):
    """Files and folders of this Mac into /tmp of the database container, {path there: path here}. The container is read-only,
    which `docker cp` refuses even for its folder in memory, so they go in through a program inside it."""
    with tempfile.TemporaryFile() as bundle:
        with tarfile.open(fileobj=bundle, mode='w') as archive:
            for there, here in files.items():
                if not there.startswith('/tmp/') or '..' in there.split('/'):
                    raise ValueError('only /tmp of the database container can be written')
                archive.add(here, there.removeprefix('/tmp/'))
        bundle.seek(0)
        done = subprocess.run(['docker', 'exec', '--interactive', container, 'tar', '-x', '-o', '-f', '-', '-C', '/tmp'], stdin=bundle, capture_output=True, timeout=TOOL_TIMEOUT)
    if done.returncode:
        raise SystemExit(f'files could not be put in the database container: tar ended with {done.returncode}')


def relay_database(go, arch, state):
    """Migrating is an explicit operator step, never an application start hook. The database is on an internal network,
    which Docker will not publish, so the tool runs inside its container and reaches it over loopback."""
    step('preparing the relay database')
    compose = compose_command()
    run(*compose, 'up', '--detach', '--wait', 'database')
    tool, operator = RUNTIME/'maps-db', PRIVATE/'operator-dsn'
    run(go, 'build', '-trimpath', '-o', tool, './cmd/maps-db', env={**go_environment(), 'GOOS': 'linux', 'GOARCH': arch})
    operator.write_text(f"postgres://maps_bootstrap:{state['database_password']}@127.0.0.1:5432/maps?sslmode=disable")
    operator.chmod(0o600)
    put_in_database({'/tmp/maps-db': tool, '/tmp/operator-dsn': operator})
    try:
        for action in ('bootstrap', 'migrate'):
            run(*compose, 'exec', '--no-TTY', 'database', '/tmp/maps-db', '--dsn-file', '/tmp/operator-dsn', '--local-insecure', action)
    finally:
        run(*compose, 'exec', '--no-TTY', 'database', 'rm', '-f', '/tmp/maps-db', '/tmp/operator-dsn')
    sql = (f"CREATE ROLE relay_runtime LOGIN NOINHERIT PASSWORD '{state['relay_password']}';"
           'GRANT maps_relay TO relay_runtime;GRANT CONNECT ON DATABASE maps TO relay_runtime;')
    run(*compose, 'exec', '--no-TTY', 'database', 'psql', '-X', '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap', '-d', 'maps', input=sql)


def write_config(state, origin):
    (PRIVATE/'database_password').write_text(state['database_password'])
    (PRIVATE/'relay-dsn').write_text(f"postgres://relay_runtime:{state['relay_password']}@database:5432/maps"
                                     '?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem')
    (PRIVATE/'relay-aes-key').write_text(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip('='))
    (PRIVATE/'security-journal-key').write_bytes(secrets.token_bytes(32))
    (PRIVATE/'java-adapter.json').write_text(json.dumps({
        'identity': {'url': 'https://identity:8446', 'authority': AUTHORITY, 'audience': AUDIENCE, 'ca_file': '/run/maps/identity-ca.pem',
                     'certificate_file': '/run/maps/edge-client.pem', 'key_file': '/run/maps/edge-client-key.pem'},
        'public_origin': origin, 'base_path': '/', 'gateway_peer_uri': 'spiffe://maps.local/gateway',
        'relay_dsn_file': '/run/maps/relay-dsn', 'relay_key_file': '/run/maps/relay-aes-key', 'capacity': 10000,
        'listener': {'certificate_file': '/run/maps/edge-server.pem', 'key_file': '/run/maps/edge-server-key.pem',
                     'client_ca_file': '/run/maps/gateway-ca.pem'}}, indent=2))
    shutil.copyfile(ROOT/'deploy/Caddyfile.production.example', RUNTIME/'Caddyfile')


def identity_cache_image():
    """The published identity cache (deploy/Dockerfile.identity-cache). It has no password because the shared
    RateLimitingService connects without one; only the internal identity_data network reaches it."""
    found, failures = pins.load()
    if 'redis' not in found:
        raise SystemExit('; '.join(f for f in failures if f.startswith('redis:')))
    return pins.reference('redis', found['redis'])


def write_environment(state, images, repo, origin, port, http_port):
    pins = json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
    values = dict(
        MAPS_REPO_ROOT=ROOT, MAPS_RUNTIME_DIR=RUNTIME, MAPS_PUBLIC_HOST='localhost', MAPS_PUBLIC_ORIGIN=origin,
        MAPS_PROXY_HTTPS_BIND=f'127.0.0.1:{port}', MAPS_PROXY_HTTP_BIND=f'127.0.0.1:{http_port}',
        MAPS_POSTGIS_IMAGE=pins['postgis'], MAPS_PROXY_IMAGE=images['proxy'] or pins['gateway'], MAPS_APP_IMAGE=images['maps'],
        MAPS_GATEWAY_IMAGE=images['gateway'], MAPS_LOCAL_IDENTITY_IMAGE=images['identity'], MAPS_LOCAL_IDENTITY_CACHE_IMAGE=images['identity-cache'] or identity_cache_image(),
        MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD=state['store_password'], MAPS_LOCAL_STORE_PASSWORD=state['store_password'],
        MAPS_GATEWAY_CLIENT_KEY_SECRET=state['client_key_secret'],
        MAPS_LOCAL_IDENTITY_PORT=state['identity_port'],
        MAPS_LOCAL_IDENTITY_SETTINGS=repo/'Deployment/identity-service.yml', MAPS_LOCAL_IDENTITY_AUTHORITY=AUTHORITY, MAPS_LOCAL_IDENTITY_AUDIENCE=AUDIENCE,
        MAPS_LOCAL_IDENTITY_DB_PASSWORD=state['identity_db_password'],
        MAPS_LOCAL_IDENTITY_HMAC_SECRET=state['hmac_secret'], MAPS_LOCAL_AUCTION_TOKEN_SECRET=state['auction_secret'],
        # Declared by the map-data profile, which this stack does not start; compose still resolves them. A folder is absolute:
        # compose reads a relative one as the name of a volume and refuses the project.
        MAPS_PUBLIC_IMAGE='unused', MAPS_ASSETS_IMAGE='unused', MAPS_MARTIN_IMAGE='unused', MAPS_MARTIN_DSN='unused',
        MAPS_RELEASE_IMAGE='unused', MAPS_VALHALLA_IMAGE='unused', MAPS_NOMINATIM_IMAGE='unused', MAPS_NATIONAL_DIR='/unused',
        MAPS_SEARCH_DIR='/unused', MAPS_BASEMAP_DIR='/unused')
    env = RUNTIME/'compose.env'
    env.write_text(''.join(f'{key}={value}\n' for key, value in values.items()))
    env.chmod(0o600)


def probe(origin):
    """A real request through proxy, gateway and edge. The proxy's local certificate is not one a machine trusts."""
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    def status():
        try:
            return urllib.request.urlopen(origin+'/api/v1/maps-session/session', context=context, timeout=4).status
        except urllib.error.HTTPError as failure:
            return failure.code
        except OSError:
            return None
    wait_for('the stack', lambda: status() == 200)


def up(args):
    if STATE.exists():
        raise SystemExit('already prepared; run `down` first (this stack is disposable and rebuilt from the working trees)')
    if shutil.which('docker') is None or subprocess.run(['docker', 'info'], capture_output=True).returncode:
        raise SystemExit('Docker is not running; start it and try again')
    if not (ROOT/'apps/web/node_modules/.bin/vite').exists():
        raise SystemExit('apps/web dependencies are missing; run `python3 scripts/dev/labouffe_ui.py build` then `npm --prefix apps/web ci --ignore-scripts`')
    repo = workspace(args.workspace)
    arch = {'arm64': 'arm64', 'aarch64': 'arm64', 'x86_64': 'amd64', 'amd64': 'amd64'}[os.uname().machine]
    if arch != 'arm64':
        raise SystemExit('the pinned local images in config/toolchain/stack-images.json are ARM64 only')
    PRIVATE.mkdir(mode=0o700, parents=True)
    RUNTIME.chmod(0o700)
    state = {name: secrets.token_hex(32) for name in ('store_password', 'database_password', 'relay_password', 'identity_db_password',
                                                      'hmac_secret', 'auction_secret', 'client_key_secret')}
    state.update(identity_port=free_port(), port=args.port)
    STATE.write_text(json.dumps(state))
    STATE.chmod(0o600)
    origin = f'https://localhost:{args.port}'
    step('generating throwaway certificates and keys')
    certificates(args.java_home, state['store_password'])
    write_config(state, origin)
    images = {'identity': java_image(repo/'IdentityService', 'IdentityService', args.java_home, f'{PROJECT}-identity:current', args.identity_jar),
              'gateway': args.gateway_image or java_image(repo/'ApiGateway', 'ApiGateway', args.java_home, f'{PROJECT}-gateway:current'),
              'maps': maps_image(args.go, arch, f'{PROJECT}-maps:current'), 'proxy': args.proxy_image, 'identity-cache': args.identity_cache_image}
    web()
    write_environment(state, images, repo, origin, args.port, free_port())
    relay_database(args.go, arch, state)
    step('starting IdentityService, the gateway, the Maps services and the proxy')
    run(*compose_command(), 'up', '--detach', '--wait', '--wait-timeout', '150', timeout=200)
    probe(origin)
    step(f'ready: {origin} (the browser will warn about the local certificate)')
    print(f'identity (mTLS only): https://localhost:{state["identity_port"]}\n'
          'sign-in code:         python3 scripts/dev/local_identity_stack.py otp --phone <number>\n'
          'stop and remove:      python3 scripts/dev/local_identity_stack.py down')


def otp(args):
    value = run(*compose_command(), 'exec', '--no-TTY', 'identity-cache', 'redis-cli', '--raw', 'GET', f'OTP:{args.phone}:LOGIN').strip()
    print(value or 'no current code for that number; request one first')


def remove_runtime():
    """The sealed routing graph and search index are read-only directories, which rmtree cannot empty."""
    for path in [RUNTIME, *RUNTIME.rglob('*')] if RUNTIME.is_dir() else []:
        if path.is_dir() and not path.is_symlink():
            path.chmod(0o700)
    shutil.rmtree(RUNTIME, ignore_errors=not RUNTIME.exists())


def down(_):
    if not (RUNTIME/'compose.env').exists():
        remove_runtime()
        print('nothing to remove')
        return
    values = dict(line.split('=',1) for line in (RUNTIME/'compose.env').read_text().splitlines() if '=' in line and not line.startswith('#'))
    owned=[]
    for feature,key in [('postal','MAPS_SYNTHETIC_POSTAL_INPUTS'),('discovery','MAPS_LOCAL_DISCOVERY_INPUTS'),('routing','MAPS_SYNTHETIC_ROUTING_INPUTS')]:
        volume=values.get(key)
        if volume:
            if volume!=PROJECT+'-'+feature+'-inputs':raise ValueError('Owned local feature volume required')
            labels=json.loads(run('docker','volume','inspect','--format','{{json .Labels}}',volume))
            if not isinstance(labels,dict) or labels.get('maps.local.feature')!=feature:raise ValueError('Local feature volume ownership mismatch')
            owned.append(volume)
    run(*compose_command(), 'down', '--volumes', '--remove-orphans', '--timeout', '10')
    for volume in owned:run('docker','volume','rm',volume)
    remove_runtime()
    print('removed')


def status(_):
    if not (RUNTIME/'compose.env').exists():
        print('not running')
        return
    print(run(*compose_command(), 'ps', '--all', '--format', 'table {{.Service}}\t{{.Status}}\t{{.Ports}}'), end='')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['up', 'otp', 'status', 'down'])
    parser.add_argument('--workspace', type=Path, help='directory holding IdentityService, ApiGateway and Deployment')
    parser.add_argument('--port', type=int, default=8443, help='local HTTPS port')
    parser.add_argument('--phone', help='for otp: the number, exactly as it was submitted')
    parser.add_argument('--java-home', type=Path, default=Path(os.environ.get('JAVA_HOME', '/opt/homebrew/opt/openjdk@21')))
    parser.add_argument('--go', type=Path, default=Path(shutil.which('go') or ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'))
    parser.add_argument('--gateway-image', help='use this published gateway image instead of building ApiGateway')
    parser.add_argument('--proxy-image', help='use this proxy image, already here, instead of the pinned one')
    parser.add_argument('--identity-cache-image', help='use this identity cache image, already here, instead of the pinned one')
    parser.add_argument('--identity-jar', type=Path, help='use this packaged IdentityService jar instead of building it')
    args = parser.parse_args()
    if args.action == 'otp' and not args.phone:
        parser.error('otp needs --phone')
    {'up': up, 'otp': otp, 'status': status, 'down': down}[args.action](args)


if __name__ == '__main__':
    sys.exit(main())
