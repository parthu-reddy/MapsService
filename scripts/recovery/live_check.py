#!/usr/bin/env python3
"""Read-only: is the deployed edge serving normally, and does its security journal agree with its register?

    python3 scripts/recovery/live_check.py [--previous-digest sha256:...] [--out FILE]

It starts, stops and writes nothing on the server (remote.py's own script file is removed when the call ends). The
journal's codes are verified there with the key, which is never printed; only counts, times and yes/no answers come back.
docs/development/RECOVERY-SECURITY-FENCE.md describes the rules it checks. `ready_for_recovery_run` says whether the
database has a permission change newer than the register, which a fenced start needs to prove its history without an approval.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))

JOURNAL_PY = r"""import hashlib, hmac, json, os, re, sys
folder, key_path = sys.argv[1:3]
key = open(key_path, 'rb').read()
MAC = re.compile(rb'"mac":"([0-9a-f]*)"}$')

def good(raw):
    found = MAC.search(raw)
    return bool(found) and hmac.compare_digest(hmac.new(key, MAC.sub(b'"mac":""}', raw), hashlib.sha256).hexdigest().encode(), found.group(1))

def read(name):
    with open(os.path.join(folder, name), 'rb') as handle:
        return handle.read()

def survey():
    names, out = sorted(os.listdir(folder)), dict(register='absent')
    files = [n for n in names if n.endswith('.jsonl')]
    out['files'] = len(files)
    out['foreign_files'] = len([n for n in names if n not in files and n not in ('register.json', 'register.tmp', 'aside')])
    held = {}
    if 'register.json' in names:
        raw = read('register.json').rstrip(b'\n')
        out['register'] = 'valid' if good(raw) else 'altered'
        if out['register'] == 'valid':
            held = json.loads(raw)
            out.update(since=held['since'], changes=held['changes'], losses=len(held['lost']), approval=bool(held['approval_sha256']), positions=len(held['positions']))
    mutations = before_register = 0
    unverified, disagree, seen = [], [], set()
    for name in files:
        raw = read(name)
        lines = raw[:raw.rfind(b'\n')+1].splitlines()
        rows = [json.loads(line) for line in lines]
        previous, chained = '', True
        for n, (line, row) in enumerate(zip(lines, rows), 1):
            chained = chained and good(line) and row['sequence'] == n and row['previous_sha256'] == previous and (row['kind'] == 'genesis') == (n == 1)
            previous = hashlib.sha256(MAC.sub(b'"mac":""}', line)).hexdigest()
        if not chained:
            unverified.append(name)
        mutations += max(0, len(rows)-1)
        at = held.get('positions', {}).get(name[:-6])
        seen.add(name[:-6])
        if at:
            agrees = 0 < at['sequence'] <= len(rows) <= at['sequence']+1 and rows[at['sequence']-1]['mac'] == at['mac']
        else:
            old = not rows or not rows[0].get('register')
            before_register += old
            agrees = old or rows[0]['register'] == held.get('register') and len(rows) <= 2
        if not agrees:
            disagree.append(name)
    missing = [n for n in held.get('positions', {}) if n not in seen]
    out.update(recorded_changes=mutations, files_from_before_the_register=before_register, unverified=len(unverified), disagree=len(disagree)+len(missing))
    return out

for _ in range(5):  # a change may be recorded meanwhile: an answer counts only when the register stood still
    path = os.path.join(folder, 'register.json')
    before = read('register.json') if os.path.exists(path) else b''
    out = survey()
    if (read('register.json') if os.path.exists(path) else b'') == before:
        break
print('journal=' + json.dumps(out))
"""

LOG_PY = r"""import collections, json, re, sys
# The edge writes two formats: JSON from its own loggers, and Go's plain default lines for its start, journal, readiness and breakers.
PLAIN = re.compile(r'(\d{4})/(\d\d)/(\d\d) (\d\d:\d\d:\d\d) (.*)')
rows, times, lines = collections.Counter(), {}, 0
name = lambda v: v if isinstance(v, str) and re.fullmatch(r'[A-Za-z_]{1,60}', v) else '-' if v in (None, '') else 'other'

def parse(line):
    try:
        row = json.loads(line)
        if isinstance(row, dict):
            return row
    except ValueError:
        pass
    found = PLAIN.match(line)
    if not found:
        return dict(level='unstructured')
    at, text = '-'.join(found.group(1, 2, 3))+'T'+found.group(4), found.group(5)
    level = re.match(r'(DEBUG|INFO|WARN|ERROR) (.*)', text)
    if level:
        fields = dict(re.findall(r' (operation|error_kind)=(\w+)', text))
        return dict(fields, time=at, level=level.group(1), msg=re.split(r' \w+=', level.group(2))[0])
    if text.startswith('http: TLS handshake error from '):  # somebody connected without a valid certificate and was refused
        return dict(time=at, level='PLAIN', msg='tls_handshake_error')
    return dict(time=at, level='unstructured')

for line in sys.stdin:
    lines += 1
    row = parse(line)
    msg = name(row.get('msg'))
    if msg == 'other':  # a sentence is never printed: its operation says which one it was
        msg = name(row.get('operation')) if row.get('operation') else msg
    if row.get('level') not in ('DEBUG', 'INFO') or msg.startswith(('recovery_', 'security_journal')):
        kind = (name(row.get('level')), msg, name(row.get('error_kind')))
        rows[kind] += 1
        at = str(row.get('time'))[:19]
        if re.fullmatch(r'[0-9T:-]{19}', at):  # a warning at the start of the services means less than one now
            times.setdefault(kind, [at, at])[1] = at
print('log=' + json.dumps(dict(lines=lines, notable=[dict(level=k[0], msg=k[1], error_kind=k[2], lines=n, first=times.get(k, [None])[0], last=times.get(k, [None])[-1]) for k, n in sorted(rows.items())])))
"""

SQL = """BEGIN READ ONLY;
SELECT json_build_object('spatial',(SELECT json_build_object('events',count(*),'newest',max(recorded_at) AT TIME ZONE 'UTC') FROM spatial.permission_events),
  'routing',(SELECT json_build_object('events',count(*),'newest',max(recorded_at) AT TIME ZONE 'UTC') FROM routing.permission_events));
COMMIT;"""

SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; exit 0; }
e=$($C ps -q edge); [ "$(echo "$e" | grep -c .)" = 1 ] || fail edge_count
setting() { docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$e" | sed -n "s/^$1=//p"; }
echo "edge=$(docker inspect --format '{"state":"{{.State.Status}}","restarts":{{.RestartCount}},"oom_killed":{{.State.OOMKilled}},"started_at":"{{.State.StartedAt}}","image":"{{.Config.Image}}"}' "$e")"
echo "recovery_mode=$(setting MAPS_RECOVERY_MODE)"
echo "approval_file=$(setting MAPS_RECOVERY_APPROVAL_FILE)"
echo "fixed_instance=$(setting MAPS_INSTANCE)"
docker logs "$e" 2>&1 | python3 -c '__LOG_PY__' || fail log
J=$(docker volume inspect --format '{{.Mountpoint}}' __PROJECT___security_journal) || fail volume
S=$(docker volume inspect --format '{{.Mountpoint}}' __PROJECT___edge_secrets) || fail secrets
echo "folder=$(stat -c '%u:%g %a' "$J")"
echo "free_bytes=$(df --output=avail -B1 "$J" | tail -1 | tr -d ' ')"
python3 -c '__JOURNAL_PY__' "$J" "$S/security-journal-key" 2>/dev/null || fail journal
permissions=$(printf '%s\n' '__SQL__' | $C exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps 2>/dev/null) && [ -n "$permissions" ] || fail database
echo "permissions=$permissions"
[ -z "__PREVIOUS__" ] || echo "previous_image=$(docker images --digests --format '{{.Digest}}' | grep -cx '__PREVIOUS__')"
for f in edge-server.pem gateway-ca.pem database-ca.pem edge-client.pem identity-ca.pem; do
  echo "certificate_$f=$(openssl x509 -noout -enddate -in "$S/$f" 2>/dev/null | cut -d= -f2)"
done
"""


def script(compose, project, previous=''):
    quoted = {name: text.replace("'", "'\\''") for name, text in dict(LOG_PY=LOG_PY, JOURNAL_PY=JOURNAL_PY, SQL=SQL).items()}
    text = SCRIPT
    for mark, value in dict(quoted, COMPOSE=compose, PROJECT=project, PREVIOUS=previous).items():
        text = text.replace(f'__{mark}__', value)
    return text


def read(text):
    values = dict(line.split('=', 1) for line in text.splitlines() if '=' in line and not line.startswith('failed:'))
    out = {k: json.loads(v) if v.startswith('{') else v for k, v in values.items()}
    out['failed'] = [line[7:] for line in text.splitlines() if line.startswith('failed:')]
    return out


def judge(out):
    journal, edge = out.get('journal') or {}, out.get('edge') or {}
    notable = (out.get('log') or {}).get('notable')
    checks = dict(
        edge_running=edge.get('state') == 'running' and edge.get('restarts') == 0 and edge.get('oom_killed') is False,
        normal_mode=out.get('recovery_mode') == '' and out.get('approval_file') == '',
        journal_usable=notable is not None and not any(row['msg'].startswith('security_journal') for row in notable),
        no_errors_logged=notable is not None and not any(row['level'] == 'ERROR' for row in notable),
        every_line_known=notable is not None and not any(row['level'] in ('unstructured', '-', 'other') for row in notable),  # a crash writes plain text
        register_valid=journal.get('register') == 'valid',
        register_agrees=journal.get('register') == 'valid' and not any(journal[k] for k in ('losses', 'unverified', 'disagree', 'foreign_files')),
        folder_private=out.get('folder') == '65532:65532 700')
    ledgers = out['permissions'] if isinstance(out.get('permissions'), dict) else {}
    # Both are UTC; the first 19 characters are the date and time to the second.
    ready = bool(journal.get('since')) and len(ledgers) == 2 and all(v['newest'] is None or v['newest'][:19] > journal['since'][:19] for v in ledgers.values())
    return dict(checks=checks, passed=not out['failed'] and bool(ledgers) and all(checks.values()), ready_for_recovery_run=ready)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--previous-digest', default='')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    import re
    if args.previous_digest and not re.fullmatch(r'sha256:[0-9a-f]{64}', args.previous_digest):
        parser.error('a digest is sha256:<64 hex>')
    import remote
    import stack
    out = read(remote.run(remote.load_target(), script(stack.COMPOSE, stack.PROJECT, args.previous_digest), 'recovery_live', 'check', timeout=90, root=True, retain_stderr=False))
    out.update(judge(out))
    text = json.dumps(out, indent=1, sort_keys=True)+'\n'
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text, end='')
    return 0 if out['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
