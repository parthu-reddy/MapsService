#!/usr/bin/env python3
"""Which images a publish builds, and the pins it writes afterwards (FasterPipeline P3.5).

    publish_plan.py decide --commit SHA [--ask "IMAGE IMAGE"] --out PLAN   (gate job)
    publish_plan.py go-build IMAGE --revision SHA                          (build job of a Go image)
    publish_plan.py join --plan PLAN --digests FOLDER --out FOLDER         (one index for an image with several platforms)
    publish_plan.py settle --plan PLAN --digests FOLDER                    (pins job)

An image is built when it was asked for, its inputs changed since its pin, its refresh is due (images with system
packages), or the registry no longer holds its digest. Every other image keeps its pin byte for byte.

The plan holds every pin as it was and the time it was made, which becomes _BUILT. So running a later job of an old run
again can neither make an image look newer than it is nor replace a pin written since.

Each build answers with one file holding its digest, named <image>--<platform>, or <image>--index for a joined one.
`settle` fails closed: the files must be exactly those the plan expects, and nothing is written until every check holds.
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_provenance  # noqa: E402
import image_inputs  # noqa: E402
import ocir_cleanup  # noqa: E402
import pins  # noqa: E402

TIME = '%Y-%m-%dT%H:%M:%SZ'


class PlanError(Exception):
    """A reason nothing may be published or pinned."""


def part(name, platform):
    return f"{name}--{platform.replace('/', '-')}"


def reason(image, pin, *, asked, now, refresh_days):
    """Why this image is built whatever the registry holds, or None."""
    if asked:
        return 'asked for by hand'
    if image.fingerprint != pin['inputs']:
        return f"inputs changed since {pin['commit'][:12]}"
    age = now - datetime.strptime(pin['built'], TIME).replace(tzinfo=timezone.utc)
    if image.entry['system_packages'] and not timedelta(0) <= age < timedelta(days=refresh_days):
        return f"refresh due: built {pin['built']}"
    return None


def identity(entry, commit, root):
    """(tag, source) of an image built now: what it is built from, not always this repository's commit."""
    read = lambda path: json.loads((Path(root)/path).read_text())
    if 'commits' in entry:
        repository = entry['commits']['repositories'][0]
        built_from = read(entry['commits']['file'])[repository]
        return built_from, f'{repository}@{built_from}'
    if 'mirror' in entry:
        mirror = entry['mirror']
        source = read(mirror['file'])['images'][mirror['image']]['platforms'][mirror['platform']]
        return f"upstream-{source.rsplit('@sha256:', 1)[1][:12]}", source
    return commit, f"MapsService@{commit} {entry['dockerfile']}"


def decide(commit, *, exists, asked=(), now=None, root=pins.ROOT, pins_dir=pins.PINS):
    if not pins.COMMIT.fullmatch(commit):
        raise PlanError('the commit must be a full commit')
    now = now or datetime.now(timezone.utc)
    images = image_inputs.images(commit, root)
    unknown = set(asked)-set(images)
    if unknown:
        raise PlanError(f'unknown images: {sorted(unknown)}')
    found, failures = pins.load(pins_dir)
    if failures:
        raise PlanError('; '.join(failures))
    refresh_days = json.loads((Path(root)/image_inputs.CONFIG).read_text())['refresh_days']
    why = {name: reason(image, found[name], asked=name in asked, now=now, refresh_days=refresh_days)
           for name, image in images.items()}
    unchanged = [name for name in images if not why[name]]
    with concurrent.futures.ThreadPoolExecutor(max_workers=ocir_cleanup.CLEANUP_WORKERS) as pool:
        for name, held in zip(unchanged, pool.map(lambda name: exists(name, found[name]['digest']), unchanged)):
            if not held:
                why[name] = 'the registry no longer holds its digest'
    build = {}
    for name, image in images.items():
        if why[name]:
            tag, source = identity(image.entry, commit, root)
            build[name] = dict(reason=why[name], tag=tag, source=source, inputs=image.fingerprint,
                               platforms=image.entry['platforms'])
    return dict(commit=commit, built=now.strftime(TIME), build=build,
                pins={name: (Path(pins_dir)/f'{name}.env').read_text() for name in images})


def registry_holds(name, digest):
    """Whether the image and everything its index names are in the registry. Any other answer than 404 stops the plan."""
    host, prefix = ocir_cleanup.registry_parts()
    client = ocir_cleanup.RegistryClient(f'https://{host}', prefix, *ocir_cleanup.credentials(host))
    token = client.bearer_token(name)
    manifest = client.manifest(name, digest, token)
    return manifest is not None and all(client.manifest(name, child, token) for child in manifest['children'])


def outputs(plan, root=pins.ROOT):
    """What the workflow's jobs read: one row for each Dockerfile build, and the jobs that are not one."""
    config = json.loads((Path(root)/image_inputs.CONFIG).read_text())
    rows, result = [], dict(gateway='', mirror_tag='', mirror_source='', join='')
    for name, image in plan['build'].items():
        entry = config['images'][name]
        if 'commits' in entry:
            result['gateway'] = 'true'
        elif 'mirror' in entry:
            result.update(mirror_tag=image['tag'], mirror_source=image['source'])
        else:
            repository = f'{pins.registry()}/{name}'
            several = len(entry['platforms']) > 1
            if several:
                result['join'] = 'true'
            for platform in entry['platforms']:
                rows.append(dict(
                    image=name, platform=platform, answer=part(name, platform), runner=entry['runners'][platform],
                    file=entry['dockerfile'], context=entry['context'], push_minutes=entry['push_minutes'],
                    go=config['go']['version'] if 'go' in entry else '',
                    tags='' if several else f"{repository}:{image['tag']}",
                    outputs=f'type=image,name={repository},push-by-digest=true,name-canonical=true,push=true' if several else ''))
    return dict(result, builds=json.dumps(rows))


def go_build(name, revision, root=pins.ROOT):
    """Build one Go image's binaries as images.json says, and refuse one that is not a clean build of the commit."""
    config = json.loads((Path(root)/image_inputs.CONFIG).read_text())
    settings, go = config['go'], config['images'][name]['go']
    binaries = []
    for command in go['commands']:
        binary = f"{go['output']}/{command}"
        subprocess.run(['go', 'build', *settings['flags'], '-o', binary, f'./cmd/{command}'], cwd=root, check=True,
                       env={**os.environ, **settings['env']})
        binaries.append(str(Path(root)/binary))
    if build_provenance.main(['--revision', revision, *binaries]):
        raise PlanError(f'{name}: a binary is not a clean build of {revision}')


def read_digests(folder):
    """answer name -> digest, one file for each build."""
    found = {}
    for path in sorted(Path(folder).iterdir()):
        digest = path.read_text().strip()
        if not pins.DIGEST.fullmatch(digest):
            raise PlanError(f'{path.name}: the push reported no digest')
        found[path.name] = digest
    return found


def join(plan, digests, run=subprocess.run):
    """Join the platform digests of each planned image that has several into one index: answer name -> digest."""
    def buildx(*args):
        return run(['docker', 'buildx', 'imagetools', *args], check=True, stdout=subprocess.PIPE, text=True).stdout
    joined = {}
    for name, image in plan['build'].items():
        if len(image['platforms']) < 2:
            continue
        repository = f'{pins.registry()}/{name}'
        missing = [platform for platform in image['platforms'] if part(name, platform) not in digests]
        if missing:
            raise PlanError(f'{name}: no build for {missing}')
        buildx('create', '--tag', f"{repository}:{image['tag']}",
               *(f'{repository}@{digests[part(name, platform)]}' for platform in image['platforms']))
        digest = json.loads(buildx('inspect', f"{repository}:{image['tag']}", '--format', '{{json .Manifest}}'))['digest']
        index = json.loads(buildx('inspect', f'{repository}@{digest}', '--format', '{{json .Manifest}}'))
        platforms = sorted(f"{m['platform']['os']}/{m['platform']['architecture']}" for m in index['manifests']
                           if m['platform']['os'] != 'unknown')
        if platforms != sorted(image['platforms']):
            raise PlanError(f'{name}: the index holds {platforms}')
        joined[f'{name}--index'] = digest
    return joined


def settle(plan, digests, *, pins_dir=pins.PINS):
    """Write the pin of every image built, and only then."""
    build = plan['build']
    if set(plan['pins']) != set(pins.IMAGES) or not set(build) <= set(pins.IMAGES):
        raise PlanError('the plan does not cover exactly the published images')
    final = {name: f'{name}--index' if len(image['platforms']) > 1 else part(name, image['platforms'][0])
             for name, image in build.items()}
    expected = set(final.values()) | {part(name, p) for name, image in build.items() for p in image['platforms']}
    if set(digests) != expected:
        raise PlanError(f'planned but not built: {sorted(expected-set(digests))}; '
                        f'built but not planned: {sorted(set(digests)-expected)}')
    for name, text in plan['pins'].items():
        path = Path(pins_dir)/f'{name}.env'
        if not path.exists() or path.read_text() != text:
            raise PlanError(f'{name}: its pin changed after the plan was made')
    texts = {}
    for name, image in build.items():
        values = dict(TAG=image['tag'], DIGEST=digests[final[name]], SOURCE=image['source'], COMMIT=plan['commit'],
                      INPUTS=image['inputs'], BUILT=plan['built'])
        texts[name] = ''.join(f"{name.upper().replace('-', '_')}_{key}={value}\n" for key, value in values.items())
        try:
            pins.parse(name, texts[name])
        except pins.PinError as failure:
            raise PlanError(str(failure)) from failure
    for name, text in texts.items():
        (Path(pins_dir)/f'{name}.env').write_text(text)
    return sorted(texts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('decide')
    command.add_argument('--commit', required=True)
    command.add_argument('--ask', default='')
    command.add_argument('--out', required=True, type=Path)
    command = commands.add_parser('go-build')
    command.add_argument('image')
    command.add_argument('--revision', required=True)
    for name in ('join', 'settle'):
        command = commands.add_parser(name)
        command.add_argument('--plan', required=True, type=Path)
        command.add_argument('--digests', required=True, type=Path)
        if name == 'join':
            command.add_argument('--out', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'decide':
            plan = decide(args.commit, asked=args.ask.replace(',', ' ').split(), exists=registry_holds)
            args.out.write_text(json.dumps(plan, indent=2)+'\n')
            for name in pins.IMAGES:
                print(f'{name}: ' + (f"build, {plan['build'][name]['reason']}" if name in plan['build'] else 'keep'))
            with open(os.environ['GITHUB_OUTPUT'], 'a') as file:
                file.writelines(f'{key}={value}\n' for key, value in outputs(plan).items())
        elif args.command == 'go-build':
            go_build(args.image, args.revision)
        else:
            plan, digests = json.loads(args.plan.read_text()), read_digests(args.digests)
            if args.command == 'join':
                for name, digest in join(plan, digests).items():
                    (args.out/name).write_text(digest+'\n')
            else:
                print(f"pinned: {', '.join(settle(plan, digests)) or 'nothing was built'}")
    except (PlanError, image_inputs.InputError, ocir_cleanup.CleanupError, pins.PinError, subprocess.CalledProcessError) as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
