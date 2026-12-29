#!/usr/bin/env python3
"""Fails on a known fault in Go code that this project really calls (govulncheck and vuln.go.dev; needs the network).

  python3 scripts/security/go_vulnerabilities.py

govulncheck is asked about modules only; no source leaves the machine. A fault in a package that is imported but never
called does not fail. A finding that is accepted for now stands in config/security/accepted-go-findings.json as
{"GO-YYYY-NNNN package.function in FOLDER": {"reason": ..., "until": "YYYY-MM-DD"}}, with the rules of
scripts/security/npm_audit.py. It covers that one function in that one module folder: a new use of the same fault fails.
"""
import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/lib'), str(ROOT/'scripts/security')]
import go_scanners  # noqa: E402
import npm_audit  # noqa: E402

ACCEPTED = ROOT/'config/security/accepted-go-findings.json'
ENTRY = r'GO-\d{4}-\d{4,} \S+ in \S+'


def messages(text):
    decoder, rest = json.JSONDecoder(), text.strip()
    while rest:
        value, end = decoder.raw_decode(rest)
        rest = rest[end:].lstrip()
        yield value


def called(text):
    """{(advisory, package.function): (module, version, fixed version)} of one `govulncheck -json`, called code only."""
    config, modules, found = {}, [], {}
    for message in messages(text):
        config = message.get('config', config)
        modules += message.get('SBOM', {}).get('modules', [])
        finding = message.get('finding')
        if finding and finding['trace'][0].get('function'):  # without a function it is only imported or required
            frame = finding['trace'][0]
            name = '.'.join(filter(None, (frame.get('receiver', '').lstrip('*'), frame['function'])))
            found[finding['osv'], frame.get('package', frame['module']) + '.' + name] = (
                frame['module'], frame.get('version', '?'), finding.get('fixed_version') or '')
    if config.get('scanner_name') != 'govulncheck' or config.get('scan_level') != 'symbol' or not modules:
        raise ValueError('govulncheck gave no complete scan')
    return found


def problems(found, accepted, today):
    """`found` is {module folder: called faults}. Every line is a reason to fail."""
    out, seen = [], set()
    for folder, faults in found.items():
        for (advisory, use), (module, version, fixed) in sorted(faults.items()):
            name = f'{advisory} {use} in {folder}'
            seen.add(name)
            entry = accepted.get(name)
            if entry is None:
                out.append(f'{folder}: {use} is called and has {advisory} ({module} {version}); ' + (f'fixed by {module} {fixed}' if fixed else 'no fix yet'))
            elif entry['until'] < today:
                out.append(f'{name} was accepted until {entry["until"]}')
    out += [f'{name} is accepted and no longer reported: remove it' for name in sorted(set(accepted) - seen)]
    return out


def scan(binary, env, folder):
    done = subprocess.run([binary, '-json', './...'], cwd=ROOT/folder, env=env, capture_output=True, text=True, timeout=250)
    if done.returncode:  # with -json a found fault ends with 0, so anything else is a failed scan
        raise ValueError(f'{folder}: govulncheck ended with {done.returncode}: {done.stderr.strip()[-400:]}')
    return called(done.stdout)


def main():
    accepted = npm_audit.read_accepted(ACCEPTED, ENTRY)
    binary, env = go_scanners.build('govulncheck')
    found = {folder: scan(binary, env, folder) for folder in go_scanners.MODULES}
    wrong = problems(found, accepted, datetime.date.today().isoformat())
    for line in wrong:
        print('  govulncheck: ' + line)
    print(json.dumps(dict(operation='go_vulnerabilities', modules=len(found), called=sum(map(len, found.values())), problems=len(wrong))))
    return int(bool(wrong))


if __name__ == '__main__':
    sys.exit(main())
