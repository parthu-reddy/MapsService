#!/usr/bin/env python3
"""The verdicts of every planted-defect spec: run them all in parts, keep them in one small record, compare two records.

    mutation_verdicts.py run --out DIR [--skip SPEC:NAME ...] [--queue COMMAND]   # one mutate.py run for each spec
    mutation_verdicts.py collect REPORT... --out RECORD                          # mutate.py reports -> one record
    mutation_verdicts.py compare BEFORE AFTER [--allow-missing SPEC:NAME ...]    # exit 1 on any difference

`run` keeps DIR/<spec>/mutations.json for each spec, and does not repeat a spec whose report was made from this very checkout:
an interrupted run goes on where it stopped. --queue puts a command before each part, such as a script that waits
for a quiet machine, so others get a turn between the parts. A record is {spec: {"sha256", "verdicts": {name: outcome}}}.
A defect of a spec that has no verdict is a difference, never a pass. The defects of a newer spec have no earlier verdict:
`compare` lists them as new, and they too must be killed.
"""
import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Refused(Exception):
    pass


def specs(root=ROOT):
    return sorted({p for top in ('tests', 'internal', 'proxy') for pattern in ('mutations/*.json', '*_mutations.json')
                   for p in (root/top).rglob(pattern) if 'node_modules' not in p.parts})


def sha(data):
    return hashlib.sha256(data).hexdigest()


def checkout(root):
    """One hash over HEAD and everything git sees changed or untracked, so a report is reused only for the same files."""
    def git(*args):
        return subprocess.run(['git', '--no-optional-locks', '-C', str(root), *args], check=True, capture_output=True).stdout
    digest = hashlib.sha256(git('rev-parse', 'HEAD') + git('diff', 'HEAD', '--binary'))
    for name in git('ls-files', '--others', '--exclude-standard', '-z').split(b'\0'):
        path = root/os.fsdecode(name)
        if name and path.is_file():
            digest.update(name + b'\0' + path.read_bytes())
    return digest.hexdigest()


def spec_name(text, known):
    """The spec a report names, by its path in this repository; reports hold the path their run was given."""
    found = [name for name in known if text == name or text.endswith('/' + name)]
    return found[0] if len(found) == 1 else None


def collect(reports, root=ROOT):
    """Later reports win for a defect both hold; a report of another version of its spec counts only for defects it still has."""
    known = {str(p.relative_to(root)): json.loads(p.read_text()) for p in specs(root)}
    record = {}
    for path in sorted(reports, key=lambda p: p.stat().st_mtime):
        document = json.loads(path.read_text())
        name = spec_name(document['spec'], known)
        if not name:
            raise Refused(f'{path}: not a report of a spec of this repository')
        names = {entry['name'] for entry in known[name]}
        verdicts = record.setdefault(name, dict(sha256=sha((root/name).read_bytes()), verdicts={}))['verdicts']
        verdicts.update({r['mutation']: r['outcome'] for r in document['results'] if r['mutation'] in names})
    return {name: dict(row, verdicts=dict(sorted(row['verdicts'].items()))) for name, row in sorted(record.items())}


def compare(before, after, allowed=(), root=ROOT):
    """(differences, new defects). Judged over every defect of every spec in the checkout."""
    differences, new = [], []
    for path in specs(root):
        name = str(path.relative_to(root))
        for entry in json.loads(path.read_text()):
            defect = f"{name}:{entry['name']}"
            old = (before.get(name) or {}).get('verdicts', {}).get(entry['name'])
            now = (after.get(name) or {}).get('verdicts', {}).get(entry['name'])
            if now is None:
                if defect not in allowed:
                    differences.append(f'{defect}: no verdict now')
            elif old is None:
                new.append(defect)
                if now != 'killed':
                    differences.append(f'{defect}: new, and {now}')
            elif now != old:
                differences.append(f'{defect}: was {old}, now {now}')
    return differences, new


def run(out, skip=(), queue='', root=ROOT):
    """Every spec, one after another; True when every defect was killed."""
    state, passed = checkout(root), True
    unknown = set(skip) - {f"{p.relative_to(root)}:{e['name']}" for p in specs(root) for e in json.loads(p.read_text())}
    if unknown:
        raise Refused(f'--skip names no defect: {sorted(unknown)}')
    for path in specs(root):
        name = str(path.relative_to(root))
        folder = out/name.removesuffix('.json').replace('/', '__')
        done = folder/'checkout'
        if done.is_file() and done.read_text() == state:
            print(f'kept {name}', flush=True)
            passed = passed and all(r['outcome'] == 'killed' for r in json.loads((folder/'mutations.json').read_text())['results'])
            continue
        done.unlink(missing_ok=True)
        (folder/'mutations.json').unlink(missing_ok=True)
        names = [e['name'] for e in json.loads(path.read_text())]
        chosen = [n for n in names if f'{name}:{n}' not in skip]
        code = subprocess.run([*shlex.split(queue), sys.executable, str(root/'scripts/testing/mutate.py'), str(path), '--out', str(folder),
                               *(chosen if len(chosen) < len(names) else [])], cwd=root).returncode
        print(f'{"passed" if code == 0 else "FAILED"} {name}', flush=True)
        passed = passed and code == 0
        if checkout(root) != state:
            raise Refused('the checkout changed during the run')
        if (folder/'mutations.json').is_file():
            done.write_text(state)
    return passed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    command = commands.add_parser('run')
    command.add_argument('--out', type=Path, required=True)
    command.add_argument('--skip', action='append', default=[])
    command.add_argument('--queue', default='')
    command = commands.add_parser('collect')
    command.add_argument('reports', nargs='+', type=Path)
    command.add_argument('--out', type=Path, required=True)
    command = commands.add_parser('compare')
    command.add_argument('before', type=Path)
    command.add_argument('after', type=Path)
    command.add_argument('--allow-missing', action='append', default=[])
    args = parser.parse_args(argv)
    try:
        if args.command == 'run':
            return 0 if run(args.out.resolve(), args.skip, args.queue) else 1
        if args.command == 'collect':
            record = collect(args.reports)
            args.out.write_text(json.dumps(record, indent=1) + '\n')
            print(f"{sum(len(r['verdicts']) for r in record.values())} verdicts of {len(record)} specs")
            return 0
        differences, new = compare(json.loads(args.before.read_text()), json.loads(args.after.read_text()), args.allow_missing)
        for line in differences:
            print(f'DIFFERS {line}')
        print(f'{len(differences)} differences, {len(new)} new defects, {len(args.allow_missing)} not run by agreement')
        return 1 if differences else 0
    except Refused as failure:
        print(f'FAIL {failure}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
