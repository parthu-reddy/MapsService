#!/usr/bin/env python3
"""Build the national basemap on this Mac through the reviewed operator path, then check every tile.

    python3 scripts/national/build_basemap.py --approved-by "WHO, WHEN" [--source FILE --bounds W,S,E,N]

The policy is config/operator/national-basemap.local.split.policy.json with the hash of today's profile and the published
engine; the approval names who agreed to this build. Both go beside the result, under .tools/national/. --source and
--bounds build a smaller extract through the same path, for a trial. Nothing is published: scripts/deploy/national_basemap.py
prepares a finished build for the server, and refuses one that breaks a limit of config/basemap-audit.json.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/performance'))
import p14_oracle  # noqa: E402

RESOURCES = ROOT / 'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources'
SOURCE = RESOURCES / 'india-261018.osm.pbf'
WATER = ROOT / '.tools/national/sources/water-polygons-20261228/water-polygons-split-3857.zip'
OUT = ROOT / '.tools/national'


def policy(source, bounds, base=None):
    """The reviewed policy for today's profile and engine; for another extract, its own hash, size and bounds."""
    p = dict(base or json.loads(p14_oracle.BUILD_BASE_POLICY.read_text()), engine_image=p14_oracle.planetiler_image(),
             profile_sha256=p14_oracle.load.sha(p14_oracle.BUILD_PROFILE))
    if source != SOURCE:
        with open(source, 'rb') as file:
            p.update(source_sha256=hashlib.file_digest(file, 'sha256').hexdigest(), source_bytes=source.stat().st_size)
    if bounds:
        p['bounds'] = bounds
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--approved-by', required=True)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--bounds', type=lambda text: [float(v) for v in text.split(',')])
    args = parser.parse_args()
    source, stamp = args.source.resolve(), time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    if (source == SOURCE) != (args.bounds is None):
        parser.error('--source and --bounds go together')
    folder = OUT / ('india-basemap' if source == SOURCE else 'trial-basemap')
    review = OUT / 'reviews' / stamp
    folder.mkdir(parents=True, exist_ok=True)
    review.mkdir(parents=True)
    raw = json.dumps(policy(source, args.bounds), indent=1).encode()
    (review / 'policy.json').write_bytes(raw)
    (review / 'approval.json').write_text(json.dumps(p14_oracle.build_approval(raw, args.approved_by)))
    env = dict(os.environ, GOTOOLCHAIN='local', GOFLAGS='-mod=readonly', GOCACHE=str(ROOT / '.tools/go-cache'), GOPATH=str(ROOT / '.tools/go-path'))
    subprocess.run([str(p14_oracle.GO), 'build', '-o', str(review / 'maps-national-tiles'), './cmd/maps-national-tiles'], cwd=ROOT, env=env, check=True)
    built = folder / stamp
    subprocess.run([str(review / 'maps-national-tiles'), '--source', str(source), '--water', str(WATER), '--profile', str(p14_oracle.BUILD_PROFILE), '--output', str(built),
                    '--policy', str(review / 'policy.json'), '--policy-sha256', hashlib.sha256(raw).hexdigest(), '--approval', str(review / 'approval.json')], check=True)
    subprocess.run(['node', '--max-old-space-size=4096', 'scripts/national/verify_archive.mjs', str(built), str(built / 'verified.json')], cwd=ROOT, check=True)
    print(built)


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as failed:
        sys.exit(f'refused: {Path(failed.cmd[0]).name} ended with {failed.returncode}')
