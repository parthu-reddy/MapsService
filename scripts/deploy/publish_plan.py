#!/usr/bin/env python3
"""Which images a publish builds, and the pins it writes afterwards (FasterPipeline P3.5).

`decide` runs in the gate job. An image is built when it was asked for, its inputs changed since its pin, its refresh is
due (images with system packages), or the registry no longer holds its digest. Every other image is kept.

`settle` runs in the pins job and fails closed: the digests received must be exactly those planned, a kept image's pin
must still be the text the plan saw, and nothing is written until all of that holds.

    publish_plan.py decide --commit SHA [--ask IMAGE,IMAGE] --out plan.json
    publish_plan.py settle --plan plan.json --digests FOLDER
"""
import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import image_inputs  # noqa: E402
import ocir_cleanup  # noqa: E402
import pins  # noqa: E402

TIME = '%Y-%m-%dT%H:%M:%SZ'


class PlanError(Exception):
    """A reason nothing may be published or pinned."""


def reason(name, image, pin, *, asked, now, refresh_days, exists):
    """Why this image is built, or None to keep it."""
    if name in asked:
        return 'asked for by hand'
    if image.fingerprint != pin['inputs']:
        return f"inputs changed since {pin['commit'][:12]}"
    age = now - datetime.strptime(pin['built'], TIME).replace(tzinfo=timezone.utc)
    if image.entry['system_packages'] and not timedelta(0) <= age < timedelta(days=refresh_days):
        return f"refresh due: built {pin['built']}"
    if not exists(name, pin['digest']):
        return 'the registry no longer holds its digest'
    return None


def decide(commit, *, asked=(), now=None, exists, root=pins.ROOT, pins_dir=pins.PINS):
    if not pins.COMMIT.fullmatch(commit):
        raise PlanError('the commit must be a full commit')
    images = image_inputs.images(commit, root)
    refresh_days = json.loads((Path(root)/image_inputs.CONFIG).read_text())['refresh_days']
    unknown = set(asked)-set(images)
    if unknown:
        raise PlanError(f'unknown images: {sorted(unknown)}')
    found, failures = pins.load(pins_dir)
    if failures:
        raise PlanError('; '.join(failures))
    build, keep = {}, {}
    for name, image in images.items():
        why = reason(name, image, found[name], asked=set(asked), now=now or datetime.now(timezone.utc),
                     refresh_days=refresh_days, exists=exists)
        if why:
            build[name] = dict(reason=why, inputs=image.fingerprint, platforms=image.entry['platforms'])
        else:
            keep[name] = (Path(pins_dir)/f'{name}.env').read_text()
    return dict(commit=commit, build=build, keep=keep)


def registry_holds(name, digest):
    """Whether the image and everything its index names are in the registry. Any other answer than 404 stops the plan."""
    host, prefix = ocir_cleanup.registry_parts()
    client = ocir_cleanup.RegistryClient(f'https://{host}', prefix, *ocir_cleanup.credentials(host))
    token = client.bearer_token(name)
    manifest = client.manifest(name, digest, token)
    return manifest is not None and all(client.manifest(name, child, token) for child in manifest['children'])


def settle(plan, received, *, built, pins_dir=pins.PINS):
    """Write the pin of every image built. `received`: image -> dict(tag, digest, source), one for each planned image."""
    build, keep = plan['build'], plan['keep']
    if set(build) & set(keep) or set(build) | set(keep) != set(pins.IMAGES):
        raise PlanError('the plan does not name every image exactly once')
    if set(received) != set(build):
        raise PlanError(f'planned but not built: {sorted(set(build)-set(received))}; '
                        f'built but not planned: {sorted(set(received)-set(build))}')
    for name, text in keep.items():
        path = Path(pins_dir)/f'{name}.env'
        if not path.exists() or path.read_text() != text:
            raise PlanError(f'{name}: its pin changed after the plan was made')
    texts = {}
    for name, image in received.items():
        prefix = name.upper().replace('-', '_')
        values = dict(TAG=image['tag'], DIGEST=image['digest'], SOURCE=image['source'], COMMIT=plan['commit'],
                      INPUTS=build[name]['inputs'], BUILT=built)
        texts[name] = ''.join(f'{prefix}_{key}={value}\n' for key, value in values.items())
        try:
            pins.parse(name, texts[name])
        except pins.PinError as failure:
            raise PlanError(str(failure)) from failure
    for name, text in texts.items():
        (Path(pins_dir)/f'{name}.env').write_text(text)
    return sorted(texts)


def read_digests(folder):
    """The build jobs' answers: one <image>.json each, holding exactly tag, digest and source."""
    received = {}
    for path in sorted(Path(folder).iterdir()):
        value = json.loads(path.read_text())
        if path.suffix != '.json' or set(value) != {'tag', 'digest', 'source'}:
            raise PlanError(f'{path.name}: not a build answer')
        received[path.stem] = value
    return received


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('decide')
    one.add_argument('--commit', required=True)
    one.add_argument('--ask', default='')
    one.add_argument('--out', required=True, type=Path)
    two = commands.add_parser('settle')
    two.add_argument('--plan', required=True, type=Path)
    two.add_argument('--digests', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'decide':
            asked = args.ask.replace(',', ' ').split()
            plan = decide(args.commit, asked=asked, exists=registry_holds)
            args.out.write_text(json.dumps(plan, indent=2)+'\n')
            for name in pins.IMAGES:
                why = plan['build'].get(name, {}).get('reason')
                print(f'{name}: ' + (f'build, {why}' if why else 'keep, nothing changed'))
        else:
            written = settle(json.loads(args.plan.read_text()), read_digests(args.digests),
                             built=datetime.now(timezone.utc).strftime(TIME))
            print(f"pinned: {', '.join(written) or 'nothing was built'}")
    except (PlanError, image_inputs.InputError, ocir_cleanup.CleanupError, pins.PinError) as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
