#!/usr/bin/env python3
"""Validate the Oracle staging deployment plan and keep target secrets out of Git.

Exit 0 when the plan structure holds and no tracked or untracked-but-not-ignored file contains a private-key block or
the target host. Exit 1 lists every failure (paths only, never the matched content).
"""
import stat
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remote  # noqa: E402

ROOT = remote.ROOT
PLAN = ROOT/'docs/deployment/OracleStagingDeployment'
PHASE_FILES = {'plan.md', 'checklist.md', 'validation.md'}
OPTIONAL = {'HumanResponsibility', 'mistakes_and_improvements.md'}
KEY_MARKERS = [b'-----BEGIN ' + kind + b'PRIVATE KEY-----' for kind in (b'', b'RSA ', b'EC ', b'OPENSSH ', b'DSA ', b'ENCRYPTED ')]


def structure():
    failures = []
    if not (PLAN/'README.md').is_file():
        failures.append('README.md missing')
    # By number, not by name: as text, Phase10 sorts before Phase2.
    phases = sorted((p for p in PLAN.iterdir() if p.is_dir() and p.name.startswith('Phase')), key=lambda p: int(p.name[5:p.name.index('_')]))
    numbers = [int(p.name[5:p.name.index('_')]) for p in phases]
    if numbers != list(range(1, len(phases) + 1)):
        failures.append(f'phase numbering not sequential: {numbers}')
    for phase in phases:
        names = {p.name for p in phase.iterdir()}
        if PHASE_FILES - names:
            failures.append(f'{phase.name}: missing {sorted(PHASE_FILES - names)}')
        if names - PHASE_FILES - OPTIONAL:
            failures.append(f'{phase.name}: unexpected {sorted(names - PHASE_FILES - OPTIONAL)}')
        human = phase/'HumanResponsibility'
        if human.is_dir():
            missing = {'human-responsibility.md', 'checklist.md'} - {p.name for p in human.iterdir()}
            if missing:
                failures.append(f'{phase.name}/HumanResponsibility: missing {sorted(missing)}')
    return failures


def secrets_scan(target):
    files = subprocess.run(['git', 'ls-files', '-z', '-co', '--exclude-standard'], cwd=ROOT, capture_output=True, check=True).stdout
    needles = [*KEY_MARKERS, target['host'].encode()]
    failures = []
    for name in filter(None, files.split(b'\0')):
        path = ROOT/name.decode()
        if not path.is_file() or path.is_symlink():
            continue
        data = path.read_bytes()
        if any(needle in data for needle in needles):
            failures.append(f'secret or target address in {name.decode()}')
    return failures


def target_guard():
    failures = []
    path = remote.target_path()
    if subprocess.run(['git', 'check-ignore', '-q', str(path)], cwd=ROOT).returncode != 0:
        failures.append('target file is not ignored by Git')
    if stat.S_IMODE(path.stat().st_mode) != 0o600:
        failures.append('target file mode is not 0600')
    return failures


def main():
    try:
        target = remote.load_target()
    except remote.RemoteError as failure:
        print(f'target unusable: {failure.kind}')
        return 1
    failures = structure() + target_guard() + secrets_scan(target)
    for failure in failures:
        print('FAIL', failure)
    if failures:
        return 1
    print(f'plan valid: {len(list(PLAN.glob("Phase*")))} phases; no key block or target address in repository files')
    return 0


if __name__ == '__main__':
    sys.exit(main())
