#!/usr/bin/env python3
"""Phase 9 guard proof: `stack.py configure --fixtures <copy with production_admitted: true>` must refuse (exit 1,
`map data refused`) before building or sending anything. Copies the prepared fixtures to a scratch directory, flips
every `production_admitted` flag, runs the real command, and writes a receipt. Exit 0 only if the refusal happened and
no managed state (web build input, receipts of `configure`) changed.

    python3 scripts/deploy/guard_proof.py
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT/'.tools/deploy/oracle-staging'
OUT = ROOT/'evidence/deploy/oracle-staging/stack'


def tree(path):
    digest = hashlib.sha256()
    for item in sorted(Path(path).rglob('*')):
        if item.is_file():
            digest.update(str(item.relative_to(path)).encode() + item.read_bytes())
    return digest.hexdigest()


def main():
    before = (tree(RUNTIME/'public-maps'), tree(RUNTIME/'map-assets'), sorted(p.name for p in (ROOT/'evidence/deploy/oracle-staging/config').glob('*')))
    with tempfile.TemporaryDirectory() as scratch:
        for name in ('public-maps', 'map-assets'):
            shutil.copytree(RUNTIME/name, Path(scratch)/name)
        flipped = []
        for manifest in Path(scratch).rglob('manifest.json'):
            value = json.loads(manifest.read_text())
            if 'production_admitted' in value:
                value['production_admitted'] = True
                manifest.write_text(json.dumps(value))
                flipped.append(str(manifest.relative_to(scratch)))
        run = subprocess.run([sys.executable, str(ROOT/'scripts/deploy/stack.py'), 'configure', '--fixtures', scratch],
                             capture_output=True, text=True)
    after = (tree(RUNTIME/'public-maps'), tree(RUNTIME/'map-assets'), sorted(p.name for p in (ROOT/'evidence/deploy/oracle-staging/config').glob('*')))
    checks = dict(manifests_flipped=len(flipped) >= 2, exit_code_1=run.returncode == 1,
                  message='map data refused' in run.stderr + run.stdout, runtime_unchanged=before == after)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = OUT/f'{stamp}-guard-proof.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(schema_version=1, kind='phase9-guard-proof', flipped=flipped, exit_code=run.returncode,
                                   output=(run.stderr + run.stdout).strip(), checks=checks), indent=2) + '\n')
    print(out.relative_to(ROOT), checks)
    return 0 if all(checks.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
