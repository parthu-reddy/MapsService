#!/usr/bin/env python3
"""Owned E2E stack for the PR 28 review: proxy -> ApiGateway -> Go edge -> Java IdentityService.

Reuses scripts/dev/local_identity_stack.py and local_routing_fixture.py with an owned
Compose project, runtime directory, routing volume and image tags, so the shared
`maps-local-identity` preview is never touched.

  up    build Java (integration-branch clones) and Maps images, start, provision areas/routing
  down  remove only this project's containers, volumes, images and runtime files
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'scripts/dev'))
import local_identity_stack as stack  # noqa: E402

PROJECT = 'maps-review-gwoverflow'
JAVA_WORKSPACE = Path('/Users/parthureddy/Documents/MapsDependenciesClones.nosync/gw-overflow-e2e-java')
RETAINED = Path('/Users/parthureddy/Documents/MapsDependenciesClones.nosync/MapsService/.tools/local-identity')
GOROOT = Path('/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go')

stack.PROJECT = PROJECT
stack.RUNTIME = ROOT/'.tools/gw-overflow-e2e/local-identity'
stack.PRIVATE = stack.RUNTIME/'private'
stack.STATE = stack.RUNTIME/'state.json'
ROUTING_VOLUME = PROJECT+'-routing-inputs'
ROUTING_IMAGE = PROJECT+'-routing:local'
# The production file pins ingress to 172.30.240.0/24, which the shared preview already
# holds. This owned override moves only this project's ingress and the gateway's matching
# trusted-proxy range; nothing else in the production composition changes.
INGRESS_SUBNET = '172.30.242.0/24'
OVERRIDE = stack.RUNTIME/'compose.gwoverflow-ingress.json'
_compose_command = stack.compose_command


def compose_command():
    OVERRIDE.parent.mkdir(parents=True, exist_ok=True)
    OVERRIDE.write_text(json.dumps({
        'services': {'gateway': {'environment': {'MAPS_GATEWAY_TRUSTED_PROXIES': INGRESS_SUBNET}}},
        'networks': {'ingress': {'ipam': {'config': [{'subnet': INGRESS_SUBNET}]}}}}))
    return [*_compose_command(), '--file', OVERRIDE]


stack.compose_command = compose_command


def docker(*argv):
    return subprocess.run(['docker', *argv], capture_output=True, text=True, timeout=120)


def owned_containers():
    return docker('ps', '-aq', '--filter', 'label=com.docker.compose.project='+PROJECT).stdout.split()


def up(port):
    assert ROOT.name == 'MapsService-gw-overflow', 'review worktree required'
    if owned_containers():
        raise SystemExit(PROJECT+' already has containers; run down first')
    for name in ('IdentityService', 'ApiGateway', 'Deployment'):
        if subprocess.run(['git', '-C', str(JAVA_WORKSPACE/name), 'status', '--porcelain'], capture_output=True, text=True).stdout:
            raise SystemExit(name+' clone is dirty')
    os.environ['GOROOT'] = str(GOROOT)
    os.environ['PATH'] = str(GOROOT/'bin')+os.pathsep+os.environ['PATH']
    stack.RUNTIME.parent.mkdir(parents=True, exist_ok=True)
    stack.up(argparse.Namespace(workspace=JAVA_WORKSPACE, port=port, java_home=Path('/opt/homebrew/opt/openjdk@21'),
                                go=GOROOT/'bin/go'))
    # Private areas/routing: reuse the retained sealed synthetic graph and corpus.
    import local_routing_fixture as routing
    routing.DB = PROJECT+'-database-1'
    routing.VOLUME = ROUTING_VOLUME
    routing.IMAGE = ROUTING_IMAGE
    shutil.copytree(RETAINED/'routing-graph', stack.RUNTIME/'routing-graph', symlinks=False)
    work = stack.RUNTIME/'routing-fixture'
    work.mkdir(mode=0o700, exist_ok=True)
    shutil.copyfile(RETAINED/'routing-fixture/profile-corpus.json', work/'profile-corpus.json')
    sys.argv = ['local_routing_fixture.py']
    routing.main()
    print(json.dumps({'project': PROJECT, 'origin': f'https://localhost:{port}', 'runtime': str(stack.RUNTIME)}))


def down():
    if owned_containers() or (stack.RUNTIME/'compose.env').exists():
        subprocess.run([*compose_command(), 'down', '--volumes', '--remove-orphans', '--timeout', '10'],
                       check=True, capture_output=True, timeout=180)
    volume = docker('volume', 'inspect', '--format', '{{json .Labels}}', ROUTING_VOLUME)
    if volume.returncode == 0:
        labels = json.loads(volume.stdout)
        if labels.get('maps.local.feature') != 'routing':
            raise SystemExit('routing volume ownership mismatch')
        docker('volume', 'rm', ROUTING_VOLUME)
    for tag in (PROJECT+'-identity:current', PROJECT+'-gateway:current', PROJECT+'-maps:current', ROUTING_IMAGE):
        docker('image', 'rm', tag)
    if stack.RUNTIME.exists():
        for path in stack.RUNTIME.rglob('*'):
            if not path.is_symlink():
                path.chmod(0o700 if path.is_dir() else 0o600)
        shutil.rmtree(stack.RUNTIME)
    left = owned_containers() + docker('volume', 'ls', '-q', '--filter', 'label=com.docker.compose.project='+PROJECT).stdout.split()
    print(json.dumps({'project': PROJECT, 'remaining': left}))
    if left:
        raise SystemExit('owned resources remain')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['up', 'down'])
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    up(args.port or stack.free_port()) if args.action == 'up' else down()
