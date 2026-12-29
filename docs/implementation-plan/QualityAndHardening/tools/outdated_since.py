"""Which recorded acceptance checks were valid at a commit and are not any more. Read only.

  python3 docs/implementation-plan/QualityAndHardening/tools/outdated_since.py 2c3823209

A check is valid while every input of its receipt has the recorded hash. Inputs that Git does not hold are taken as they
are on this disk today.
"""
import functools
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'scripts/testing'))
import receipts_of  # noqa: E402


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, check=True).stdout


def main(commit):
    blobs = {name: head.split()[2] for head, name in (line.split('\t') for line in git('ls-tree', '-r', commit).decode().splitlines())}

    @functools.cache
    def now(name):
        path = ROOT/name
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None

    @functools.cache
    def then(name):
        return hashlib.sha256(git('cat-file', 'blob', blobs[name])).hexdigest() if name in blobs else now(name)

    known, valid, lost = receipts_of.receipts(ROOT), 0, []
    for check, (_, receipt) in sorted(known.items()):
        inputs = receipt['inputs_sha256'].items()
        changed = [name for name, value in inputs if now(name) != value]
        valid += not changed
        if changed and all(then(name) == value for name, value in inputs):
            lost.append(f'- {check}: ' + ', '.join(f'`{name}`' for name in changed))
    print('\n'.join(lost))
    print(f'\n{len(known)} recorded checks, {valid} valid today, {len(lost)} outdated since {commit}.')


if __name__ == '__main__':
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
