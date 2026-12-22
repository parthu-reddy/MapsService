#!/usr/bin/env python3
"""The only reader of deploy/pins/<name>.env: which registry image each compose variable runs.

A pin names one image by tag *and* digest, as the Food Delivery deployment standard requires (Deployment/pins.py): a tag
can be re-pushed, a digest cannot. `.github/workflows/publish-images.yml` writes the pins after each push.

A pin has exactly six keys, all required, each once: _TAG, _DIGEST and _SOURCE name the image; _COMMIT is the MapsService
commit whose files its input fingerprint was computed from (the one _SOURCE names, when it names one), _INPUTS that
fingerprint (scripts/deploy/image_inputs.py; no `sha256:`, which cleanup and rollback read as an image digest) and _BUILT
when it was built, in UTC.

Every image
lives under the Maps tenancy's `hyd.ocir.io/axboggo7hxqm/maps/`, never the labouffe tenancy (`axekmbadoczl`) or
`food-delivery/`, so nothing here can name a labouffe image.

    python3 scripts/deploy/pins.py --check              # exit 1 lists every missing or malformed pin
    python3 scripts/deploy/pins.py --sync-references    # point the local stack and the national builds at the pins

The publish workflow runs --sync-references after writing the pins (and commits exactly SYNCED), so the images the
local stack (config/toolchain/stack-images.json), the national search build (config/deploy/national-search.json), the
national basemap build (the planetiler entry of config/technology/P02-candidates.json and the generated
internal/nationaltiles/planetiler_pin.go) and every Valhalla run (the valhalla entry of P02-candidates.json, which the
probes read, the generated internal/nationaltiles/valhalla_pin.go for the national routing build,
config/toolchain/native-road-sdk.json and deploy/Dockerfile.routing) and the local stack's search service
(deploy/Dockerfile.discovery, on the Nominatim pin) use are exactly the published, scanned pins and never a separate
reference. Valhalla's engine *identity* (routinggraph.EngineImage, native-road-sdk.json
engine_identity) is not an image anything runs and is not synced.
Publishing deletes every unpinned Maps image (ocir_cleanup.py), so a reference written anywhere else would stop existing.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT/'deploy/pins'
CONFIG = ROOT/'config/deploy/oracle-staging.json'
# pin name -> compose variable on the Maps server. `tools` has no compose variable: stack.py up copies maps-db out of it.
# `cache` has none either: only the local stack runs it, nor `planetiler`: only the national basemap build runs it. Since
# Phase 10 the server signs in through labouffe, so `redis` has none either: only the local developer identity stand-in
# (scripts/dev/local_identity_stack.py) runs it, beside an IdentityService image that script builds itself.
IMAGES = {'app': 'MAPS_APP_IMAGE', 'gateway': 'MAPS_GATEWAY_IMAGE',
          'postgis': 'MAPS_POSTGIS_IMAGE', 'caddy': 'MAPS_PROXY_IMAGE', 'redis': None,
          'public': 'MAPS_PUBLIC_IMAGE', 'assets': 'MAPS_ASSETS_IMAGE', 'martin': 'MAPS_MARTIN_IMAGE',
          'release': 'MAPS_RELEASE_IMAGE', 'valhalla': 'MAPS_VALHALLA_IMAGE', 'nominatim': 'MAPS_NOMINATIM_IMAGE',
          'tools': None, 'cache': None, 'planetiler': None}
STACK_IMAGES = ROOT/'config/toolchain/stack-images.json'
NATIONAL_SEARCH = ROOT/'config/deploy/national-search.json'
CANDIDATES = ROOT/'config/technology/P02-candidates.json'
PLANETILER_GO = ROOT/'internal/nationaltiles/planetiler_pin.go'
VALHALLA_GO = ROOT/'internal/nationaltiles/valhalla_pin.go'
NATIVE_ROAD_SDK = ROOT/'config/toolchain/native-road-sdk.json'
ROUTING_DOCKERFILE = ROOT/'deploy/Dockerfile.routing'
DISCOVERY_DOCKERFILE = ROOT/'deploy/Dockerfile.discovery'
# Every file --sync-references writes, in order; the pins job commits exactly these besides deploy/pins.
SYNCED = {'stack': STACK_IMAGES, 'search': NATIONAL_SEARCH, 'candidates': CANDIDATES, 'planetiler_go': PLANETILER_GO,
          'valhalla_go': VALHALLA_GO, 'road_sdk': NATIVE_ROAD_SDK, 'routing_dockerfile': ROUTING_DOCKERFILE,
          'discovery_dockerfile': DISCOVERY_DOCKERFILE}
# config/toolchain/stack-images.json key -> pin it names.
STACK_PINS = {'postgis': 'postgis', 'gateway': 'caddy', 'cache': 'cache'}
# The Maps OCI tenancy (ramky1107, region HYD). The labouffe tenancy and its food-delivery/ images are never valid here:
# Maps must not be able to pull, push or pin anything of labouffe's.
MAPS_NAMESPACE = 'axboggo7hxqm'
FORBIDDEN = ('axekmbadoczl', 'food-delivery')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')
TAG = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}')
COMMIT = re.compile(r'[0-9a-f]{40}')
INPUTS = re.compile(r'[0-9a-f]{64}')
BUILT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
KEYS = ('tag', 'digest', 'source', 'commit', 'inputs', 'built')


class PinError(Exception):
    pass


def registry():
    value = json.loads(CONFIG.read_text())['registry']
    if value != f'hyd.ocir.io/{MAPS_NAMESPACE}/maps' or any(name in value for name in FORBIDDEN):
        raise PinError(f'registry must be hyd.ocir.io/{MAPS_NAMESPACE}/maps, got {value!r}')
    return value


def real_time(value):
    if not BUILT.fullmatch(value):
        return False
    try:
        datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
    except ValueError:
        return False
    return True


def parse(name, text):
    """name -> dict(tag, digest, source, commit, inputs, built). Refuses anything that does not name exactly one image."""
    if name not in IMAGES:
        raise PinError(f'{name}: unknown image')
    prefix = name.upper().replace('-', '_')
    values = {}
    for line in text.split('\n'):  # values are taken as written: nothing is trimmed into being valid
        if line.strip():
            key, sep, value = line.partition('=')
            if not sep:
                raise PinError(f'{name}: malformed line')
            if key in values:
                raise PinError(f'{name}: a key appears twice')
            if value != value.strip():
                raise PinError(f'{name}: space around a value')
            values[key] = value
    pin = {k: values.pop(f'{prefix}_{k.upper()}', '') for k in KEYS}
    if not TAG.fullmatch(pin['tag']) or pin['tag'] == 'latest':
        raise PinError(f'{name}: tag missing, malformed or mutable')
    if not DIGEST.fullmatch(pin['digest']):
        raise PinError(f'{name}: digest missing or malformed; a tag alone is never pinned')
    if not pin['source']:
        raise PinError(f'{name}: source missing')
    if not COMMIT.fullmatch(pin['commit']):
        raise PinError(f'{name}: commit missing or not a full commit')
    if any(named != pin['commit'] for named in re.findall(r'MapsService@(\S*)', pin['source'])):
        raise PinError(f'{name}: source names another commit than commit')
    if not INPUTS.fullmatch(pin['inputs']):
        raise PinError(f'{name}: inputs fingerprint missing or malformed')
    if not real_time(pin['built']):
        raise PinError(f'{name}: build time missing or not a real UTC time')
    if values:
        raise PinError(f'{name}: unexpected keys')
    return pin


def load(pins=PINS):
    found, failures = {}, []
    for name in IMAGES:
        path = pins/f'{name}.env'
        try:
            if not path.is_file():
                raise PinError(f'{name}: no pin (run the publish-images workflow)')
            found[name] = parse(name, path.read_text())
        except PinError as failure:
            failures.append(str(failure))
    for path in pins.glob('*.env') if pins.is_dir() else ():
        if path.stem not in IMAGES:
            failures.append(f'{path.stem}: unknown image')
    return found, failures


def reference(name, pin, base=None):
    return f"{base or registry()}/{name}:{pin['tag']}@{pin['digest']}"


def compose_images(pins=PINS):
    """compose variable -> pinned reference, for every image compose runs. Raises PinError listing every failure."""
    found, failures = load(pins)
    if failures:
        raise PinError('; '.join(failures))
    base = registry()
    return {variable: reference(name, found[name], base) for name, variable in IMAGES.items() if variable}


def generated_go(name, image):
    """The generated Go source naming a pinned image that a national build policy accepts as its only image."""
    const = {'planetiler': 'PlanetilerImage', 'valhalla': 'ValhallaImage'}[name]
    build = {'planetiler': 'national basemap', 'valhalla': 'national routing'}[name]
    return (f'// Code generated by scripts/deploy/pins.py --sync-references from deploy/pins/{name}.env. DO NOT EDIT.\n\n'
            'package nationaltiles\n\n'
            f'// {const} is the published, scanned {name.capitalize()} pin; the {build} policy accepts no other image.\n'
            f'const {const} = {json.dumps(image)}\n')


def sync_references(pins=PINS, paths=SYNCED):
    """Rewrite every image reference the local stack, the probes and the national builds run to the pinned images.

    Everything is computed before anything is written, so an incomplete pin set changes nothing."""
    found, failures = load(pins)
    if failures:
        raise PinError('; '.join(failures))
    base = registry()
    stack = json.loads(paths['stack'].read_text())
    stack.update({key: reference(name, found[name], base) for key, name in STACK_PINS.items()})
    search = json.loads(paths['search'].read_text())
    search['engine_image'] = reference('nominatim', found['nominatim'], base)
    candidates = json.loads(paths['candidates'].read_text())
    planetiler = reference('planetiler', found['planetiler'], base)
    candidates['images']['planetiler'].update(tag_reference=planetiler.rsplit('@', 1)[0],
                                              platforms={'linux/arm64': planetiler})
    valhalla = reference('valhalla', found['valhalla'], base)
    candidates['images']['valhalla'].update(tag_reference=valhalla.rsplit('@', 1)[0],
                                            platforms={'linux/amd64': valhalla, 'linux/arm64': valhalla})
    road_sdk = json.loads(paths['road_sdk'].read_text())
    road_sdk['image'] = valhalla
    dockerfiles = {}
    for key, image in (('routing_dockerfile', valhalla), ('discovery_dockerfile', search['engine_image'])):
        first, rest = paths[key].read_text().split('\n', 1)
        if not first.startswith('FROM '):
            raise PinError(f'{paths[key].name}: first line is not its FROM')
        dockerfiles[key] = f'FROM {image}\n'+rest
    output = {'stack': json.dumps(stack, indent=2)+'\n', 'search': json.dumps(search, indent=2)+'\n',
              'candidates': json.dumps(candidates, indent=2)+'\n', 'planetiler_go': generated_go('planetiler', planetiler),
              'valhalla_go': generated_go('valhalla', valhalla), 'road_sdk': json.dumps(road_sdk, indent=2)+'\n',
              **dockerfiles}
    for key, path in paths.items():
        path.write_text(output[key])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--sync-references', action='store_true')
    args = parser.parse_args()
    if args.sync_references:
        try:
            sync_references()
        except PinError as failure:
            print(f'FAIL {failure}')
            return 1
        return 0
    try:
        registry()
        found, failures = load()
    except PinError as failure:
        failures, found = [str(failure)], {}
    for failure in failures:
        print(f'FAIL {failure}')
    for name in sorted(found):
        print(f"ok   {name} {found[name]['tag']}@{found[name]['digest'][:19]}…")
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
