#!/usr/bin/env python3
"""An owned, isolated copy of the Maps server stack for recovery drills (P15-T011, P15-T030, P15-T031, XC-T020).

    python3 scripts/recovery/isolated_stack.py up [--port 8459] | down

It is deploy/compose.production.json with real Java sign-in, two edge replicas behind the gateway, PostGIS, the security
journal, the public map services and the sealed synthetic routing graph. It composes scripts/e2e/review_stack.py and
scripts/dev/local_identity_stack.py; it never pulls an image or fetches a file, and it touches nothing outside its own
Compose project. When a pinned image is not on this machine it uses the newest earlier pin that is, and the receipt says so.

The gateway is the deployed ApiGateway commit: its classes, compiled offline, over the newest published gateway image on
this machine whose dependencies (pom.xml) are the same.
"""
import argparse
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ['MAPS_LIVE_COMPOSE_PROJECT'] = 'maps-review-recovery'
sys.path.insert(0, str(ROOT/'scripts/e2e'))
import review_stack as review  # noqa: E402

stack, PROJECT = review.stack, review.PROJECT
SUBNET, EDGES = '172.30.247.0/24', 2
WORK = ROOT/'.tools/recovery-stack'
CONTROL = stack.RUNTIME/'control'
review.WORK, review.MAP_SERVICES = WORK, ('public', 'assets')


def git(*args, cwd=ROOT):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def present(image):
    return bool(review.docker('image', 'inspect', '--format', '{{.Id}}', image, check=False))


def local_image(name):
    """(reference, pin commit, is it the current pin): the newest pin of deploy/pins/NAME.env this machine holds."""
    path = f'deploy/pins/{name}.env'
    for position, commit in enumerate([None, *git('log', '--format=%H', '--', path).splitlines()]):
        text = (ROOT/path).read_text() if commit is None else git('show', f'{commit}:{path}')
        digest = re.search(r'_DIGEST=(sha256:[0-9a-f]{64})', text).group(1)
        reference = f'hyd.ocir.io/axboggo7hxqm/maps/{name}@{digest}'
        if present(reference):
            source = re.search(r'_SOURCE=(.*)', text)
            return dict(image=reference, current=position == 0, pin_commit=commit or 'working tree', source=source.group(1) if source else None)
    raise SystemExit(f'no published {name} image on this machine, and pulling is not allowed')


def gateway_image(java, java_home):
    base = local_image('gateway')
    if base['current']:
        return base
    repo, commit = java/'ApiGateway', base['source'].split('@')[1].split()[0]
    if git('diff', '--name-only', commit, 'HEAD', '--', 'pom.xml', 'Dockerfile', cwd=repo):
        raise SystemExit('the gateway dependencies changed since the newest local image')
    classes = repo/'target/classes'
    if not (classes/'com').is_dir():
        # Packaging needs a Maven plugin this machine does not hold; compiling does not.
        stack.run('mvn', '-o', '-q', 'compile', cwd=repo, env={'JAVA_HOME': str(java_home)})
    tag = f'{PROJECT}-gateway:current'
    review.docker('tag', base['image'], f'{PROJECT}-gateway-base:local')
    dockerfile = WORK/'Dockerfile.gateway'
    dockerfile.write_text(f'FROM {PROJECT}-gateway-base:local\nCOPY classes/ ./BOOT-INF/classes/\n')
    stack.run('docker', 'build', '--quiet', '--tag', tag, '--file', dockerfile, classes.parent)
    return dict(image=tag, current=False, base=base, classes_commit=git('rev-parse', 'HEAD', cwd=repo))


def publisher_volumes(publisher):
    """IdentityService's second factor for the one publisher account, as the server's secret install lays it out."""
    CONTROL.mkdir(mode=0o700, parents=True, exist_ok=True)
    login = CONTROL/'publisher-login.json'
    login.write_text(json.dumps(publisher)+'\n')
    login.chmod(0o600)
    hashed = subprocess.run(['/usr/sbin/htpasswd', '-niBC', '12', 'fixture'], input=publisher['password']+'\n', capture_output=True,
                            text=True, check=True, timeout=30).stdout.strip().split(':', 1)[1]
    image = local_image('postgis')['image']
    volume = f'{PROJECT}_publisher_keys'
    review.docker('volume', 'create', '--label', 'com.docker.compose.project='+PROJECT, '--label', 'com.docker.compose.volume=publisher_keys', volume)
    stack.run('docker', 'run', '--rm', '-i', '--pull', 'never', '--network', 'none', '--user', '0', '--mount', f'type=volume,src={volume},dst=/v',
              '--entrypoint', '/bin/sh', image, '-c', 'umask 077; cat > /v/password-hash && chown 1000:1000 /v/password-hash', input=hashed+'\n')


def overlay(publisher, images):
    value = review.overlay({'nominatim': 'unused'}, review.STANDARD)
    services = value['services']
    del services['release-fixture']
    services['gateway']['environment']['MAPS_GATEWAY_TRUSTED_PROXIES'] = SUBNET
    services['identity']['environment'].update(IDENTITY_MAPS_PUBLISHERSUBJECT=publisher['subject'],
                                               IDENTITY_MAPS_PUBLISHERPASSWORDFILE='/run/maps-publisher/password-hash')
    services['identity']['volumes'] = ['publisher_keys:/run/maps-publisher:ro']
    services['edge'] = {'scale': EDGES}
    services['proxy'] = {'image': images['caddy']['image']}
    services['identity-cache'] = {'image': images['redis']['image']}
    value['volumes'] = {'publisher_keys': {}}
    value['networks']['ingress']['ipam']['config'] = [{'subnet': SUBNET}]
    return value


def web(origin=None):
    """The page already built for the server; this drill reads the services, not the page."""
    source = Path(git('rev-parse', '--path-format=absolute', '--git-common-dir')).parent/'.tools/deploy/oracle-staging/web'
    target = stack.RUNTIME/'web'
    if source.is_dir():
        shutil.copytree(source, target, dirs_exist_ok=True)
    else:
        target.mkdir(exist_ok=True)
        (target/'index.html').write_text('<!doctype html><div id="root"></div>\n')


def routing_fixture():
    review.stack.step('adding the routing fixture')
    stack.run(sys.executable, ROOT/'scripts/dev/local_routing_fixture.py', '--retained-runtime', review.routing_runtime(),
              env={'GOROOT': str(review.GOROOT)}, timeout=600)
    # Published road notes show on public route inspection only where reviewed publication is on (internal/edge/routing.go).
    # Notes on areas can be published only where the areas configuration opens it (internal/edge/areas.go).
    for name, switch in (('routing-config', 'reviewed_road_publication'), ('areas-config', 'record_publication')):
        path = stack.PRIVATE/f'{name}.json'
        path.write_text(json.dumps({**json.loads(path.read_text()), switch: True}, indent=2)+'\n')
    review.compose('up', '--no-deps', '--force-recreate', '--exit-code-from', 'secrets-init', 'secrets-init')
    review.compose('up', '--no-deps', '--force-recreate', '--detach', '--wait', '--wait-timeout', '90', 'edge')


def up(args):
    if stack.STATE.exists() or any(review.labelled(kind) for kind in ('container', 'volume', 'network')):
        raise SystemExit(f'{PROJECT} already exists; run `down` first')
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', args.port)) == 0:
            raise SystemExit(f'port {args.port} is in use; pass --port')
    started, origin = time.monotonic(), f'https://localhost:{args.port}'
    os.environ['PATH'] = f'{review.GOROOT}/bin{os.pathsep}{os.environ["PATH"]}'
    WORK.mkdir(parents=True, exist_ok=True)
    jar = review.identity_jar(review.CLONES/'IdentityService/target/identity-service-0.0.1-SNAPSHOT.jar')
    java, commits = review.java_sources()
    images = {name: local_image(name) for name in ('postgis', 'caddy', 'redis', 'martin', 'valhalla')}
    images['gateway'] = gateway_image(java, args.java_home)
    publisher = {'subject': str(uuid.uuid4()), 'phone': '9000'+str(secrets.randbelow(1_000_000)).zfill(6), 'password': secrets.token_urlsafe(28)}
    stack.RUNTIME.mkdir(mode=0o700, parents=True)
    prepared = review.public_data(origin, None)
    review.write_overlay(overlay(publisher, images))
    publisher_volumes(publisher)
    stack.web = web
    stack.up(argparse.Namespace(workspace=java, port=args.port, java_home=args.java_home, go=review.GOROOT/'bin/go',
                                gateway_image=images['gateway']['image'], identity_jar=jar,
                                proxy_image=images['caddy']['image'], identity_cache_image=images['redis']['image']))
    stack.run('docker', 'exec', '-i', PROJECT+'-identity-database-1', 'sh', '-c', 'exec psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"',
              input=f"INSERT INTO users(id,phone_number) VALUES ('{publisher['subject']}','{publisher['phone']}');")
    review.map_services({'martin': images['martin']['image'], 'nominatim': 'unused'})
    routing_fixture()
    review.docker('cp', PROJECT+'-proxy-1:/data/caddy/pki/authorities/local/root.crt', CONTROL/'caddy-root.pem')
    receipt = dict(project=PROJECT, origin=origin, edges=EDGES, synthetic=True, production_admitted=False, maps_commit=git('rev-parse', 'HEAD'),
                   uncommitted=git('status', '--porcelain').splitlines(), java=commits, images=images, public_data=prepared,
                   elapsed_s=round(time.monotonic()-started, 1))
    (stack.RUNTIME/'recovery-stack.json').write_text(json.dumps(receipt, indent=2)+'\n')
    stack.step(f'ready in {receipt["elapsed_s"]} s: {origin}')


def down(_):
    env = stack.RUNTIME/'compose.env'
    if not env.is_file():
        # The rebuild drill removes the settings on purpose; without them Compose cannot find what is left.
        for kind, remove in (('container', ('rm', '--force', '--volumes')), ('network', ('network', 'rm')), ('volume', ('volume', 'rm'))):
            for name in review.labelled(kind):
                review.docker(*remove, name)
    else:
        # A start that stopped before the map services leaves folder settings Compose reads as volume names.
        os.environ.update({line.split('=', 1)[0]: '/unused' for line in env.read_text().splitlines() if line.endswith('=unused')})
    try:
        review.down(None)
    finally:
        if not review.labelled('container'):
            # Only this project's own two names; the published image they were built on stays.
            for tag in (f'{PROJECT}-gateway:current', f'{PROJECT}-gateway-base:local'):
                if present(tag):
                    review.docker('image', 'rm', tag)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=['up', 'down'])
    parser.add_argument('--port', type=int, default=8459)
    parser.add_argument('--java-home', type=Path, default=Path('/opt/homebrew/opt/openjdk@21'))
    args = parser.parse_args()
    {'up': up, 'down': down}[args.action](args)


if __name__ == '__main__':
    sys.exit(main())
