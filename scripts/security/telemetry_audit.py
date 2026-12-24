#!/usr/bin/env python3
"""P15-T008: look for private data in the logs and metrics of a running Maps stack, without ever printing a log line.

    python3 scripts/security/telemetry_audit.py scan --project maps-review-recovery [--canary-file FILE] [--out FILE]
    python3 scripts/security/telemetry_audit.py staging [--canary-file FILE] --out FILE   # the deployed stack, read only, through remote.py

`scan` reads `docker logs` of every container of one compose project. For each service it reports line and byte counts,
the hits of each class below and one *shape* per class: every word outside a fixed list becomes `a`, every digit `9`. The
report therefore holds no value from a log. `staging` runs this same file on the server and changes nothing there.

`--canary-file` holds `name=value` lines, values a drill planted in private routes, addresses, metadata, tokens or errors.
A canary is matched exactly, percent-encoded and JSON-escaped; the report names it, never its value.
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

LAT, LON = r'(?:[6-9]|[12][0-9]|3[0-7])\.[0-9]{4,}', r'(?:6[89]|[78][0-9]|9[0-7])\.[0-9]{4,}'
CLASSES = {
    'jwt': r'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
    'bearer': r'(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{12,}',
    'cookie': r'(?i)(?:__(?:Secure|Host)-[A-Za-z0-9_-]+=[A-Za-z0-9._~+/%-]{8,}|set-cookie:)',
    'private_key': r'-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'dsn_password': r'(?i)postgres(?:ql)?://[^:/\s]+:[^@\s]+@',
    'phone': r'(?<![0-9A-Za-z.])(?:\+?91[ -]?)?[6-9][0-9]{9}(?![0-9A-Za-z.])',
    'email': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}',
    'coordinates': rf'(?<![0-9.])(?:{LAT}(?![0-9.])[^\n]{{1,40}}?(?<![0-9.]){LON}|{LON}(?![0-9.])[^\n]{{1,40}}?(?<![0-9.]){LAT})(?![0-9.])',
    'request_query': r'(?i)[?&](?:q|query|street|city|postalcode|lat|lon|json|text|session)=[^&\s"]+',
    'sql_values': r'(?i)(?:DETAIL:\s+(?:Key|Failing row)|parameters: \$1|STATEMENT:.*\'[^\']+\')',
}
COMPILED = {name: re.compile(pattern) for name, pattern in CLASSES.items()}
KEPT = set('get post put delete head http status search reverse lookup route json format error detail key failing row '
           'statement parameters bearer postgres details already exists info warn debug log level q lat lon'.split())
# Rows are read as bytes and bounded, so one long line cannot exhaust the reader.
LINE_LIMIT, SHAPE_LIMIT = 65536, 160
METRIC_LABEL = re.compile(r'([A-Za-z_][A-Za-z0-9_]*)="((?:[^"\\]|\\.)*)"')


def shape(text):
    """The form of a hit with every value removed."""
    masked = re.sub(r'[^\W\d_]+', lambda m: m.group(0) if m.group(0).lower() in KEPT else 'a', text)
    return re.sub(r'[0-9]+', '9', re.sub(r'(?:[a9][-_]?){2,}', 'a', masked))[:SHAPE_LIMIT]


def canary_forms(value):
    return {value, urllib.parse.quote(value), urllib.parse.quote_plus(value), json.dumps(value)[1:-1]}


def audit_lines(lines, canaries=None):
    """Counts and shapes for one service's lines."""
    found, planted, count, size = {}, {}, 0, 0
    forms = {name: canary_forms(value) for name, value in (canaries or {}).items()}
    for line in lines:
        count, size = count + 1, size + len(line)
        line = line[:LINE_LIMIT]
        for name, pattern in COMPILED.items():
            hit = pattern.search(line)
            if hit:
                entry = found.setdefault(name, dict(lines=0, shape=shape(hit.group(0))))
                entry['lines'] += 1
        for name, values in forms.items():
            if any(value in line for value in values):
                planted[name] = planted.get(name, 0) + 1
    return dict(lines=count, bytes=size, classes=found, canaries=planted)


def metric_findings(text, limit=200):
    """Metric labels must be few and finite: no identifier, number with a fraction, path value or free text."""
    values, findings = {}, []
    for line in text.splitlines():
        if line.startswith('#'):
            continue
        for label, value in METRIC_LABEL.findall(line):
            values.setdefault(label, set()).add(value)
    for label, seen in sorted(values.items()):
        if len(seen) > limit:
            findings.append(f'{label}:unbounded')
        for value in seen:
            if re.search(r'[0-9a-f]{8}-[0-9a-f]{4}|[0-9a-fA-F]{24,}', value):
                findings.append(f'{label}:identifier')
            if label != 'le' and re.search(r'[0-9]+\.[0-9]{3,}', value):
                findings.append(f'{label}:coordinate_like')
            if any(p.search(value) for n, p in COMPILED.items() if n != 'request_query') or '?' in value or ' ' in value:
                findings.append(f'{label}:free_text')
    return sorted(set(findings)), {label: len(seen) for label, seen in values.items()}


def docker(*args):
    return subprocess.run(['docker', *args], capture_output=True, text=True, timeout=60, check=True).stdout.split('\n')


def scan(project, canaries=None):
    report = dict(schema_version=1, project=project, at=time.time(), services={})
    rows = docker('ps', '-a', '--filter', 'label=com.docker.compose.project=' + project, '--format',
                  '{{.ID}} {{.Label "com.docker.compose.service"}} {{.State}}')
    for row in filter(None, rows):
        container, service, state = row.split(' ', 2)
        process = subprocess.Popen(['docker', 'logs', '--timestamps', container], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        stamps = []

        def lines():
            for raw in process.stdout:
                stamp, _, text = raw.decode('utf-8', 'replace').partition(' ')
                stamps[1:] = [stamp]
                yield text
        result = audit_lines(lines(), canaries)
        process.wait()
        result.update(state=state, first=stamps[0] if stamps else None, last=stamps[-1] if stamps else None)
        name = service if service not in report['services'] else f'{service}#{container[:6]}'
        report['services'][name] = result
    report['findings'] = sorted(f'{service}:{name}' for service, value in report['services'].items()
                                for name in [*value['classes'], *(f'canary_{c}' for c in value['canaries'])])
    report['clean'] = bool(report['services']) and not report['findings']
    return report


def staging(canaries=None):
    """Planted values travel inside the script on stdin, never on a command line, and go to a private file that is removed."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'deploy'))
    import remote
    import stack
    source = Path(__file__).read_text()
    if '\nTELEMETRY_AUDIT_END\n' in source:
        raise SystemExit('source holds the heredoc marker')
    planted = ''.join(f'{name}={value}\n' for name, value in (canaries or {}).items())
    script = ("set -eu\numask 077\nc=$(mktemp)\ntrap 'rm -f \"$c\"' EXIT\n"
              f"cat > \"$c\" <<'TELEMETRY_CANARY_END'\n{planted}TELEMETRY_CANARY_END\n"
              f"nice -n 19 python3 - scan --project {stack.PROJECT} --canary-file \"$c\" <<'TELEMETRY_AUDIT_END'\n{source}\nTELEMETRY_AUDIT_END\n")
    return json.loads(remote.run(remote.load_target(), script, 'telemetry_audit', 'scan', timeout=300, root=True, retain_stderr=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('action', choices=['scan', 'staging'])
    parser.add_argument('--project')
    parser.add_argument('--canary-file', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    if args.action == 'scan' and not args.project:
        parser.error('scan needs --project')
    canaries = dict(line.split('=', 1) for line in args.canary_file.read_text().splitlines() if '=' in line) if args.canary_file else None
    report = staging(canaries) if args.action == 'staging' else scan(args.project, canaries)
    text = json.dumps(report, indent=1, sort_keys=True) + '\n'
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
        print(json.dumps(dict(clean=report['clean'], findings=report['findings'])))
    else:
        print(text, end='')
    return 0 if report['clean'] or args.action == 'scan' and not args.out else 1


if __name__ == '__main__':
    sys.exit(main())
