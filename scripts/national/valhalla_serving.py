#!/usr/bin/env python3
"""Derive the Valhalla serving configuration from the pinned national graph's build recipe.

    python3 scripts/national/valhalla_serving.py write   # writes .tools/national/india-routing/runtime/valhalla-serving.json

The serving file is the build recipe with exactly the overrides below; the release service refuses any other file
(internal/countryrouting DeriveServing). Both implementations are pinned by
internal/countryrouting/testdata/valhalla-{native,serving}.json. `write` starts no container and prints the new file's
SHA-256, which config/deploy/national-services.json pins as routing.serving_sha256.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GRAPH = ROOT/'.tools/national/india-routing/20261206T-valhalla-3.9.3'
SERVING = ROOT/'.tools/national/india-routing/runtime/valhalla-serving.json'
# Per graph reader, never synchronized: a synchronized cache crashed valhalla_service 3.9.3 under concurrent routes
# (double free, P13-T011 run 20261213T061511Z). Each worker thread holds two readers (loki and thor), so two threads
# hold four caches. Measured on the Oracle VM (execution/maps-priority/routing-speed): ~100 ms per short route with the
# build recipe's 64 MiB cache, ~23 ms with 1 GiB. Must equal internal/countryrouting ServingCacheBytes.
SERVING_CACHE_BYTES = 1 << 28
# Bounds the engine's record of answered requests, which it otherwise never frees
# (execution/maps-priority/p14-t007-oracle/VALHALLA-MEMORY.md). Must equal internal/countryrouting ServingTimeoutSeconds.
SERVING_TIMEOUT_SECONDS = 60
LABEL_FIELDS = ('max_reserved_labels_count_astar', 'max_reserved_labels_count_bidir_astar',
                'max_reserved_labels_count_dijkstras', 'max_reserved_labels_count_bidir_dijkstras')


class ServingError(ValueError):
    pass


def derive(native):
    """Return the serving document for a build recipe; refuse a recipe the release service would refuse."""
    serving = copy.deepcopy(native)
    try:
        status = serving['service_limits']['status']
        thor = serving['thor']
        mjolnir = serving['mjolnir']
        service = serving['httpd']['service']
    except (KeyError, TypeError):
        raise ServingError('build recipe lacks service_limits.status, thor, mjolnir or httpd.service') from None
    if status.get('allow_verbose') is not False or thor.get('clear_reserved_memory') is not False \
            or mjolnir.get('global_synchronized_cache') is not False or service.get('timeout_seconds') != -1:
        raise ServingError('build recipe already carries a serving override')
    if any(type(thor.get(field)) not in (int, float) for field in LABEL_FIELDS) \
            or type(mjolnir.get('max_cache_size')) not in (int, float):
        raise ServingError('build recipe lacks a numeric label or cache limit')
    status['allow_verbose'] = True
    thor['clear_reserved_memory'] = True
    for field in LABEL_FIELDS:
        thor[field] = 100000
    mjolnir['max_cache_size'] = SERVING_CACHE_BYTES
    service['timeout_seconds'] = SERVING_TIMEOUT_SECONDS
    return serving


def render(serving):
    return json.dumps(serving, indent=2) + '\n'


def kept(sha, out=SERVING):
    """Where an earlier serving file stays: the release image built with it accepts no other (a rollback needs it)."""
    return out.with_name(f'{out.stem}.{sha[:16]}.json')


def keep(out=SERVING):
    if out.exists():
        kept(hashlib.sha256(out.read_bytes()).hexdigest(), out).write_bytes(out.read_bytes())


def write(graph=GRAPH, out=SERVING):
    raw = render(derive(json.loads((graph/'valhalla.json').read_text())))
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists() or out.read_text() != raw:
        keep(out)
        out.write_text(raw)
    return hashlib.sha256(raw.encode()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('write',))
    parser.parse_args(argv)
    print(json.dumps(dict(serving_file=str(SERVING.relative_to(ROOT)), serving_sha256=write())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
