#!/usr/bin/env python3
"""The only reader of deploy/pins/<name>.env: which registry image each compose variable runs.

A pin names one image by tag *and* digest, as the Food Delivery deployment standard requires (Deployment/pins.py): a tag
can be re-pushed, a digest cannot. `.github/workflows/publish-images.yml` writes the pins after each push. Every image
lives under the Maps tenancy's `hyd.ocir.io/axboggo7hxqm/maps/`, never the labouffe tenancy (`axekmbadoczl`) or
`food-delivery/`, so nothing here can name a labouffe image.

    python3 scripts/deploy/pins.py --check    # exit 1 lists every missing or malformed pin
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = ROOT/'deploy/pins'
CONFIG = ROOT/'config/deploy/oracle-staging.json'
# pin name -> compose variable. identity and redis leave with the stand-in identity in Phase 10. `tools` has no compose
# variable: stack.py up copies maps-db out of it.
IMAGES = {'app': 'MAPS_APP_IMAGE', 'gateway': 'MAPS_GATEWAY_IMAGE', 'identity': 'MAPS_LOCAL_IDENTITY_IMAGE',
          'postgis': 'MAPS_POSTGIS_IMAGE', 'caddy': 'MAPS_PROXY_IMAGE', 'redis': 'MAPS_LOCAL_IDENTITY_CACHE_IMAGE',
          'public': 'MAPS_PUBLIC_IMAGE', 'assets': 'MAPS_ASSETS_IMAGE', 'martin': 'MAPS_MARTIN_IMAGE',
          'release': 'MAPS_RELEASE_IMAGE', 'valhalla': 'MAPS_VALHALLA_IMAGE', 'nominatim': 'MAPS_NOMINATIM_IMAGE',
          'tools': None}
# The Maps OCI tenancy (ramky1107, region HYD). The labouffe tenancy and its food-delivery/ images are never valid here:
# Maps must not be able to pull, push or pin anything of labouffe's.
MAPS_NAMESPACE = 'axboggo7hxqm'
FORBIDDEN = ('axekmbadoczl', 'food-delivery')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')
TAG = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}')


class PinError(Exception):
    pass


def registry():
    value = json.loads(CONFIG.read_text())['registry']
    if value != f'hyd.ocir.io/{MAPS_NAMESPACE}/maps' or any(name in value for name in FORBIDDEN):
        raise PinError(f'registry must be hyd.ocir.io/{MAPS_NAMESPACE}/maps, got {value!r}')
    return value


def parse(name, text):
    """name -> dict(tag, digest, source). Refuses anything that does not name exactly one image."""
    if name not in IMAGES:
        raise PinError(f'{name}: unknown image')
    prefix = name.upper().replace('-', '_')
    values = {}
    for line in text.splitlines():
        if line.strip():
            key, sep, value = line.partition('=')
            if not sep:
                raise PinError(f'{name}: malformed line')
            values[key.strip()] = value.strip()
    tag, digest, source = (values.get(f'{prefix}_{k}', '') for k in ('TAG', 'DIGEST', 'SOURCE'))
    if not TAG.fullmatch(tag) or tag == 'latest':
        raise PinError(f'{name}: tag missing, malformed or mutable')
    if not DIGEST.fullmatch(digest):
        raise PinError(f'{name}: digest missing or malformed; a tag alone is never pinned')
    if not source:
        raise PinError(f'{name}: source missing')
    if set(values) - {f'{prefix}_TAG', f'{prefix}_DIGEST', f'{prefix}_SOURCE'}:
        raise PinError(f'{name}: unexpected keys')
    return dict(tag=tag, digest=digest, source=source)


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


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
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
