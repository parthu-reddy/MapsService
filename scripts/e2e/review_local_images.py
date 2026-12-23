#!/usr/bin/env python3
"""Stand-ins for pinned images a review stack needs but this machine does not hold, made without downloading anything.

A pin moves with every publish, and `review_stack.py up` pulls what is missing. Where a pull is not allowed, this builds:

  gateway  an older pinned gateway image already here, with the application classes of the pinned ApiGateway commit. Allowed only
           when that commit and the image's own differ in nothing but src/, and only after recompiling the image's own commit
           reproduces the classes inside the image byte for byte.
  caddy    an older pinned proxy image already here, with this checkout's proxy binary built from verified modules, offline.

    python3 scripts/e2e/review_local_images.py --gateway-image REF --gateway-commit SHA --caddy-image REF

It prints the `--stand-in` arguments for review_stack.py, which records them. An operating-system patch in the pinned image
is the part a stand-in does not carry, so a run on one proves the application's behaviour and not the published image.
"""
import argparse
import filecmp
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLONES = Path.home()/'Documents/MapsDependenciesClones.nosync'
GOROOT = ROOT/'.tools/go/go1.27.5-darwin-arm64/go'
CLASSES = 'BOOT-INF/classes'


def run(*argv, **options):
    result = subprocess.run([str(a) for a in argv], capture_output=True, text=True, timeout=300, **options)
    if result.returncode:
        raise SystemExit(f'{Path(str(argv[0])).name} {argv[1]} failed: {(result.stderr or result.stdout).strip()[-600:]}')
    return result.stdout.strip()


def differing(first, second):
    """Files whose bytes differ or that only one side has, by path. package-info classes carry no code."""
    def files(base):
        return {str(p.relative_to(base)) for p in base.rglob('*') if p.is_file() and p.name != 'package-info.class'}
    one, two = files(first), files(second)
    return sorted(one ^ two | {name for name in one & two if not filecmp.cmp(first/name, second/name, shallow=False)})


def layered(base, files, tag, target):
    """`base`, which must be here already, with `files` (a folder) copied over `target`. Nothing is pulled."""
    run('docker', 'image', 'inspect', '--format', '{{.Id}}', base)
    with tempfile.TemporaryDirectory(prefix='maps-stand-in-') as context:
        shutil.copytree(files, Path(context)/'files')
        (Path(context)/'Dockerfile').write_text(f'FROM {base}\nCOPY files/ {target}\n')
        run('docker', 'build', '--quiet', '--pull=false', '--network', 'none', '--tag', tag, context)
    return tag


def compiled(repo, commit, libraries, lombok, java_home, out):
    source = out/'source'
    source.mkdir(parents=True)
    archive = subprocess.run(['git', '-C', repo, 'archive', commit, 'src/main'], capture_output=True, check=True).stdout
    subprocess.run(['tar', 'x', '-C', source], input=archive, check=True)
    classes = out/'classes'
    shutil.copytree(source/'src/main/resources', classes)
    run(java_home/'bin/javac', '-parameters', '-g', '--release', '21', '-encoding', 'UTF-8', '-proc:full', '-nowarn',
        '-cp', os.pathsep.join(map(str, [*sorted(libraries.glob('*.jar')), lombok])), '-processorpath', lombok, '-d', classes,
        *sorted((source/'src/main/java').rglob('*.java')))
    return classes


def gateway(image, own, repo, java_home, lombok):
    wanted = json.loads((ROOT/'deploy/java-integration.json').read_text())['ApiGateway']
    outside = [name for name in run('git', '-C', repo, 'diff', '--name-only', own, wanted).splitlines() if not name.startswith('src/')]
    if outside:
        raise SystemExit('the pinned gateway commit changes more than src/, so its image cannot be stood in for: '+', '.join(outside))
    with tempfile.TemporaryDirectory(prefix='maps-gateway-') as raw:
        work = Path(raw)
        name = run('docker', 'create', '--pull', 'never', image)
        try:
            run('docker', 'cp', '--quiet', f'{name}:/app', work/'app')
        finally:
            run('docker', 'rm', name)
        packaged, libraries = work/'app'/CLASSES, work/'app/BOOT-INF/lib'
        unlike = differing(packaged, compiled(repo, own, libraries, lombok, java_home, work/'own'))
        if unlike:
            raise SystemExit(f'recompiling {own} does not reproduce {image}: '+', '.join(unlike[:5]))
        return layered(image, compiled(repo, wanted, libraries, lombok, java_home, work/'wanted'), 'maps-review-stand-in-gateway:local', f'/app/{CLASSES}/')


def caddy(image):
    with tempfile.TemporaryDirectory(prefix='maps-proxy-') as raw:
        run(GOROOT/'bin/go', 'build', '-trimpath', '-ldflags', '-s -w', '-o', Path(raw)/'caddy', './cmd/caddy', cwd=ROOT/'proxy',
            env={**os.environ, 'GOROOT': str(GOROOT), 'GOMODCACHE': str(ROOT/'.tools/go-path/pkg/mod'), 'GOPROXY': 'off', 'GOTOOLCHAIN': 'local',
                 'GOFLAGS': '-mod=readonly', 'CGO_ENABLED': '0', 'GOOS': 'linux', 'GOARCH': 'arm64'})
        return layered(image, raw, 'maps-review-stand-in-caddy:local', '/usr/bin/')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--gateway-image', required=True)
    parser.add_argument('--gateway-commit', required=True, help='the ApiGateway commit that image was built from (its pin names it)')
    parser.add_argument('--caddy-image', required=True)
    parser.add_argument('--api-gateway', type=Path, default=CLONES/'ApiGateway')
    parser.add_argument('--java-home', type=Path, default=Path('/opt/homebrew/opt/openjdk@21'))
    parser.add_argument('--lombok', type=Path, default=Path.home()/'.m2/repository/org/projectlombok/lombok/1.18.48/lombok-1.18.48.jar')
    args = parser.parse_args()
    built = {'gateway': gateway(args.gateway_image, args.gateway_commit, args.api_gateway, args.java_home, args.lombok), 'caddy': caddy(args.caddy_image)}
    print(' '.join(f'--stand-in {name}={tag}' for name, tag in built.items()))


if __name__ == '__main__':
    main()
