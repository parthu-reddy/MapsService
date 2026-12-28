#!/usr/bin/env python3
"""Keep the web build that a full CI run just made, for review_cache_session.py --default-build.

  python3 scripts/testing/keep_default_build.py --ci evidence/P03/ci-runs/<run>/report.json --output evidence/<new folder>

Run it right after ci.py, before any browser suite: those build the page again, with test hooks. Every file must have been
written while the run's web-build stage ran; a file of a later build is refused.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import shutil
import sys

from review_parts import ROOT, full_ci, stage_output
sys.path.insert(0, str(ROOT/'scripts/lib'))
from files import sha256 as sha  # noqa: E402


def built_files(report, data, dist):
    """The files of dist, all written between the end of the stage before web-build and the end of web-build."""
    done = stage_output(report, data, 'web-build')
    since, until = done.with_name(str(int(done.stem) - 1) + '.stdout').stat().st_mtime, done.stat().st_mtime
    found = sorted(p for p in dist.rglob('*') if p.is_file())
    assert any(p.suffix == '.js' for p in found), 'no_bundles'
    other = [str(p.relative_to(dist)) for p in found if not since <= p.stat().st_mtime <= until]
    assert not other, 'not_of_this_ci_run:' + other[0]
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ci', required=True)
    ap.add_argument('--output', type=Path, required=True)
    a = ap.parse_args()
    out, report, dist = a.output.resolve(), ROOT / a.ci, ROOT / 'apps/web/dist'
    out.relative_to(ROOT / 'evidence')
    data = json.loads(report.read_text())
    assert data['passed'] and not data['errors'], 'ci_not_passed'
    full_ci(data)
    found = built_files(report, data, dist)
    out.mkdir(parents=True)
    shutil.copytree(dist, out / 'dist')
    kept = {str((out / 'dist' / p.relative_to(dist)).relative_to(out)): sha(p) for p in found}
    assert all(sha(out / name) == digest for name, digest in kept.items()), 'copy_differs'
    tool = str(Path(__file__).resolve().relative_to(ROOT))
    (out / 'report.json').write_text(json.dumps(dict(
        status='passed', errors=[], ci_report=a.ci, created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        scope='The ordinary web build of this CI run, without test hooks. Not a deployed build.',
        inputs_sha256={**data['inputs_sha256'], tool: sha(ROOT / tool)}, artifacts_sha256=kept), indent=2) + '\n')
    print(json.dumps(dict(evidence=str(out.relative_to(ROOT)), files=len(kept))))


if __name__ == '__main__':
    main()
