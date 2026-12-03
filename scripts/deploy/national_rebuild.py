#!/usr/bin/env python3
"""Preflight for rebuilding the national OSM basemap from a newer India extract, then the reusable path to the VM.

    python3 scripts/deploy/national_rebuild.py check --pbf FILE [--host local|vm]

`check` hashes the extract, refuses it unless its SHA-256 is H6-admitted (stack_build.H6_ADMITTED_SOURCES: the user
admitted one exact file on 3 Dec 2026, so a newer extract needs a new recorded decision first), sizes the build from
Planetiler's guidance and from the measured ratios of the 28 Oct 2026 national build, compares that with the free disk of
the chosen host, and prints the remaining steps. It starts no build.

Measured on the admitted extract (evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z,
build.json, native-exit.json): PBF 1,711,013,503 B; prepared feature cache 8,240,109,955 B logical; archive 3,347,718,144 B;
encode 259.46 s inside a 4 GiB cgroup (zero OOM) on 2 CPUs; the preparation pass needs the split-process recipe
(docs/data/LOCAL-INDIA-BUILD.md). Planetiler 0.10.2 guidance: 1 GB plus 5-10 times the PBF.

The build itself stays the hash-bound operator path (cmd/maps-national-tiles with a reviewed policy and approval for the exact
source); then `national_basemap.py prepare`, `national_basemap.py push`, `stack.py configure`, `stack.py deploy`.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_basemap  # noqa: E402
import stack_build  # noqa: E402

GB = 10 ** 9
MEASURED = dict(pbf=1_711_013_503, cache=8_240_109_955, archive=3_347_718_144)
RESERVE = 8 * 2 ** 30  # the local reserve of config/operator/local-india-storage.plan.json


def need(pbf_bytes):
    """Free bytes the build wants: the larger of Planetiler's upper guidance and the measured cache + archive scaled by
    size (never below the measured outputs), plus the reserve."""
    guidance = GB + 10 * pbf_bytes
    measured = (MEASURED['cache'] + MEASURED['archive']) * max(1.0, pbf_bytes / MEASURED['pbf'])
    return dict(planetiler_upper=guidance, measured_scaled=int(measured), reserve=RESERVE, required_free=int(max(guidance, measured)) + RESERVE)


def free_bytes(host):
    if host == 'local':
        return shutil.disk_usage(ROOT).free
    import remote
    out = remote.run(remote.load_target(), 'df -B1 --output=avail /opt/maps | tail -1', 'national_rebuild', 'df')
    return int(out.strip())


def check(pbf, host):
    pbf = Path(pbf)
    digest = national_basemap.sha256_file(pbf)
    size = pbf.stat().st_size
    sizing = need(size)
    free = free_bytes(host)
    admitted = digest in stack_build.H6_ADMITTED_SOURCES
    return dict(pbf=str(pbf), sha256=digest, bytes=size, h6_admitted=admitted, host=host, free_bytes=free, sizing=sizing,
                disk_sufficient=free >= sizing['required_free'],
                next=['national_basemap.py prepare --build <new build dir>', 'national_basemap.py push', 'stack.py configure', 'stack.py deploy'] if admitted
                else ['record a new H6 decision for this SHA-256 in docs/development/INPUT-DECISIONS.md, then add it to stack_build.H6_ADMITTED_SOURCES, internal/mapsource and the unit guards'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['check'])
    parser.add_argument('--pbf', required=True)
    parser.add_argument('--host', choices=['local', 'vm'], default='vm')
    args = parser.parse_args()
    result = check(args.pbf, args.host)
    print(json.dumps(result, indent=2))
    return 0 if result['h6_admitted'] and result['disk_sufficient'] else 1


if __name__ == '__main__':
    sys.exit(main())
