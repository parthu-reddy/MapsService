#!/usr/bin/env python3
"""Recovery drill steps on the Oracle staging stack (P15-T011, P15-T030, P15-T031, XC-T020).

Each step is one bounded remote script that prints named lines (`key=value`, `failed:<stage>`) and ends 0, so a failure
reaches the receipt as a name instead of a bare `remote_failed`. The checks here are pure and unit-tested; nothing in
this module contacts the VM until `main` runs.

  python3 scripts/recovery/staging_restore.py restore NAME --confirm destroy-maps-data RUN [--again]
  python3 scripts/recovery/staging_restore.py journal aside RUN [--again]
  python3 scripts/recovery/staging_restore.py journal back JOURNAL_TAR RUN
  python3 scripts/recovery/staging_restore.py journal retire RUN
  python3 scripts/recovery/staging_restore.py edge stop|fenced|normal LABEL RUN
  python3 scripts/recovery/staging_restore.py edge approved variant-b RUN --approval FILE
  python3 scripts/recovery/staging_restore.py scopes SINCE_EPOCH variant-b|variant-b-approved|variant-a|variant-a-repeat RUN
  python3 scripts/recovery/staging_restore.py incident RUN
  python3 scripts/recovery/staging_restore.py probe seed|revoke|matrix LABEL RUN [--fresh]
  python3 scripts/recovery/staging_restore.py events AREA_ID once|repeat RUN

`restore` ends every session and worker credential the dump brought back, before any service starts.
`restore` replaces the live `maps` database with a dump kept on the VM by `stack.py backup --local` (the backup at T0).
Writers (edge, spatial, routing) stop first; `DROP DATABASE ... WITH (FORCE)` ends every other connection; `pg_restore
--create` rebuilds the database with its own properties and ACL. spatial and routing start again; the edge stays stopped
until `edge fenced` starts a fresh process whose protected scopes start closed (internal/recoveryfence), so it never
serves the restored grants before the fence exists. Martin is not stopped (public map tiles must stay available); its connections end at the drop and it
reconnects, and the drill records its restart count.

The journal steps run in the database's image: the edge image is distroless (no shell, tar or find), which the first
rehearsal found (18 Dec 2026). `journal aside` copies the security journal volume to a private tar beside the backups and empties the volume (Variant
B: history unavailable). `journal back` puts a tar back after checking its SHA-256 (Variant A). It is the whole history only
if it is the last one taken aside and nothing was recorded since; any other copy opens nothing without an approval. Both need
the edge stopped: nothing may be recorded beside them.

`edge stop|fenced|normal` stops or recreates only the edge with MAPS_RECOVERY_MODE set for that process. `stack.py up` cannot do it:
its generation does not include the shell override, so it would report `reused` and leave the edge as it is.
`edge approved` starts the edge fenced with the administrator's signed approval (scripts/recovery/reapprove.py), which stands
in for a lost journal. It changes the ledgers and the journal, so it comes after Variant A, on the same dump restored once more
(`restore --again`) and with the journal taken aside once more (`journal aside --again`).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))

EVIDENCE = ROOT/'evidence/P15/recovery-oracle'
BOUNDS = ROOT/'execution/maps-priority/p15-recovery-oracle/bounds.json'
# The edge's fixed recovery scopes (cmd/maps-edge recoveryScopes): one `recovery_scope_opened` each when reconciled.
SCOPES = 4
WRITERS = ('edge', 'spatial', 'routing')
CONFIRM = 'destroy-maps-data'
DUMP_NAME = re.compile(r'^maps-[0-9]{8}T[0-9]{6}Z\.dump$')
# `journal aside` makes journal-aside-<UTC>.tar with the edges stopped; the hourly backup makes journal-<UTC>.tar beside them.
JOURNAL_NAME = re.compile(r'^journal-(aside-)?[0-9]{8}T[0-9]{6}Z\.tar$')

# The edge stays stopped: the drill starts it fenced only after choosing the journal (Variant B empty, A restored), so no
# protected answer can come from the restored database before the fence exists.
# What a dump brings back that no current authority issued: every browser session's sealed relay (one signed out after T0
# would live again) and every live worker credential (one revoked after T0 would work again; revocations are not in the
# security journal). It runs before any writer starts. People sign in again; the operator issues a new worker credential.
INVALIDATE_SQL = """BEGIN;
DELETE FROM platform.browser_identity_relays;
UPDATE spatial.machine_credentials SET revoked=true WHERE NOT revoked;
COMMIT;"""
LEFT_SQL = """SELECT (SELECT count(*) FROM platform.browser_identity_relays)||'|'||(SELECT count(*) FROM spatial.machine_credentials WHERE NOT revoked)"""

RESTORE_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; echo "finished_at=$(date -u +%s.%N)"; exit 0; }
now() { date -u +%s.%N; }
name=__NAME__; dir=__BACKUPS__
echo "restore_started_at=$(now)"
[ -f "$dir/$name" ] && [ -f "$dir/$name.sha256" ] || fail missing_backup
(cd "$dir" && sha256sum -c --quiet "$name.sha256") || fail checksum
# The hourly backup takes the same lock: it waits while the database is being replaced.
exec 9>"$dir/.backup.lock"; flock -w 600 9 || fail backup_running
echo "backup=$name sha256=$(cut -c1-64 "$dir/$name.sha256")"
# A P13/P14 load run on the VM would be invalidated by a restore (and would invalidate it): refuse while one exists.
active=$( (docker ps -aq --filter label=maps.p13-oracle; docker ps -aq --filter label=maps.p14-oracle) | wc -l)
[ "$active" = 0 ] || fail other_run_active
echo "martin_restarts_before=$(docker inspect --format '{{.RestartCount}}' $($C ps -q martin) 2>/dev/null || echo none)"
$C stop --timeout 25 __WRITERS__ >/dev/null 2>&1 || fail stop_writers
echo "writers_stopped_at=$(now)"
sql() { printf '%s\n' "$1" | $C exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d postgres; }
sql 'DROP DATABASE IF EXISTS maps WITH (FORCE)' >/dev/null 2>&1 || fail drop
echo "dropped_at=$(now)"
$C exec -T database pg_restore -U maps_bootstrap -d postgres --create --exit-on-error < "$dir/$name" >/dev/null 2>&1 || fail restore
echo "restored_at=$(now)"
mapsql() { printf '%s\n' "$1" | $C exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps; }
mapsql "__INVALIDATE__" >/dev/null 2>&1 || fail invalidate_credentials
left=$(mapsql "__LEFT__") || fail invalidate_credentials
echo "sessions_left=${left%|*} worker_credentials_left=${left#*|}"
echo "invalidated_at=$(now)"
echo "schema_version=$(printf '%s\n' '__VERSION__' | $C exec -T database psql -X -q -At -U maps_bootstrap -d maps)"
$C up --detach --no-deps --no-recreate --wait --wait-timeout 300 __DATA_WRITERS__ >/dev/null 2>&1 || fail start_writers
echo "edge_running=$($C ps -q --status running edge | wc -l)"
echo "martin_restarts_after=$(docker inspect --format '{{.RestartCount}}' $($C ps -q martin) 2>/dev/null || echo none)"
echo "finished_at=$(now)"
"""

# Taking the journal aside empties the volume and leaves only a marker that names the copy. While that marker is there and
# nothing was recorded since, the copy is the whole history and may come back with its register. Any other copy may lack
# acknowledged changes (an hourly one, an older one, one used before, any copy on a new host): it comes back without its
# register, and the edge keeps every scope closed until an administrator approves.
JOURNAL_ASIDE_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; exit 0; }
[ -z "$($C ps -q --status running edge)" ] || fail edge_running
dir=__BACKUPS__; name=journal-aside-$(date -u +%Y%m%dT%H%M%SZ).tar; image=$(docker inspect --format '{{.Config.Image}}' $($C ps -q database))
install -d -m 0700 "$dir"
docker run --rm --network none --user 0:0 --entrypoint sh -v __VOLUME__:/j -v "$dir":/b "$image" \
  -c "rm -f /j/aside && tar -C /j --numeric-owner -cpf /b/$name . && find /j -mindepth 1 -delete && echo $name > /j/aside" >/dev/null 2>&1 || fail aside
chmod 0600 "$dir/$name"; (cd "$dir" && sha256sum "$name" > "$name.sha256")
echo "journal=$name sha256=$(cut -c1-64 "$dir/$name.sha256")"
echo "journal_files_left=$(docker run --rm --network none --user 0:0 --entrypoint sh -v __VOLUME__:/j "$image" -c 'find /j -type f ! -name aside | wc -l')"
"""

# Prints whole=yes when the copy came back as the whole history. The register counts every change ever recorded under it.
JOURNAL_BACK_SH = r"""whole=no
if [ "$(cat /j/aside 2>/dev/null)" = "$1" ] && [ -z "$(find /j -name "*.jsonl")" ] && { [ ! -e /j/register.json ] || grep -q "\"changes\":0," /j/register.json; }; then
  whole=yes; without=
else without="--exclude ./register.json"; fi
find /j -mindepth 1 -delete && tar -C /j --numeric-owner $without -xpf "/b/$1" || exit 1
echo "whole=$whole"
"""

JOURNAL_BACK_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; exit 0; }
[ -z "$($C ps -q --status running edge)" ] || fail edge_running
dir=__BACKUPS__; name=__NAME__; image=$(docker inspect --format '{{.Config.Image}}' $($C ps -q database))
(cd "$dir" && sha256sum -c --quiet "$name.sha256") || fail checksum
docker run --rm --network none --user 0:0 --entrypoint sh -v __VOLUME__:/j -v "$dir":/b:ro "$image" \
  -c '__WHOLE__' sh "$name" 2>/dev/null || fail back
echo "journal=$name sha256=$(cut -c1-64 "$dir/$name.sha256")"
echo "journal_files=$(docker run --rm --network none --user 0:0 --entrypoint sh -v __VOLUME__:/j "$image" -c 'find /j -type f | wc -l')"
"""
JOURNAL_BACK_SCRIPT = JOURNAL_BACK_SCRIPT.replace('__WHOLE__', JOURNAL_BACK_SH)

# `journal retire`: moves out of the journal volume each instance file whose MAC does not verify with the current key
# and that holds only its genesis line, so it records no security change (F9: four 1 Dec 2026 files signed before OCI
# Vault took over the key). One unverifiable file fails `securityjournal.Load` for the whole history. A file that does
# not verify but holds a mutation is never moved: that needs a human decision, so nothing moves. Runs with the VM's
# python3 against the volume mountpoints; the key is read there and never printed. The edge may keep running: it
# appends only to its own current file, which verifies.
RETIRE_PY = r"""import hashlib, hmac, json, os, re, shutil, sys, time
journal, key_path, dest = sys.argv[1:4]
key = open(key_path, 'rb').read()
MAC = re.compile(rb'"mac":"([0-9a-f]*)"')

def verified(raw):
    lines = raw.splitlines()
    if not raw.endswith(b'\n') or not lines:
        return False
    for n, line in enumerate(lines, 1):
        found = MAC.search(line)
        try:
            row = json.loads(line)
        except ValueError:
            return False
        if not found or row.get('sequence') != n or (row.get('kind') == 'genesis') != (n == 1):
            return False
        body = MAC.sub(b'"mac":""', line, count=1)
        if not hmac.compare_digest(hmac.new(key, body, hashlib.sha256).hexdigest().encode(), found.group(1)):
            return False
    return True

def genesis_only(raw):
    lines = raw.splitlines()
    try:
        row = json.loads(lines[0]) if len(lines) == 1 else {}
    except ValueError:
        return False
    return row.get('kind') == 'genesis' and 'entry' not in row

if len(key) != 32:
    print('failed:key'); sys.exit(0)
files = lambda: sorted(n for n in os.listdir(journal) if n.endswith('.jsonl'))
names = files()
bad = [n for n in names if not verified(open(os.path.join(journal, n), 'rb').read())]
held = [n for n in bad if not genesis_only(open(os.path.join(journal, n), 'rb').read())]
print('journal_files=%d unverified=%d' % (len(names), len(bad)))
if held:
    print('unverified_with_mutations=%d' % len(held)); print('failed:mutation_unverified'); sys.exit(0)
if bad:
    os.makedirs(dest, mode=0o700)
    with open(os.path.join(dest, 'SHA256SUMS'), 'w') as sums:
        for n in bad:
            raw = open(os.path.join(journal, n), 'rb').read()
            sums.write('%s  %s\n' % (hashlib.sha256(raw).hexdigest(), n))
            shutil.copy2(os.path.join(journal, n), os.path.join(dest, n))
            os.chmod(os.path.join(dest, n), 0o600)
            if hashlib.sha256(open(os.path.join(dest, n), 'rb').read()).hexdigest() != hashlib.sha256(raw).hexdigest():
                print('failed:copy'); sys.exit(0)
            os.remove(os.path.join(journal, n))
    os.chmod(os.path.join(dest, 'SHA256SUMS'), 0o600)
    print('retired_dir=%s' % os.path.basename(dest))
left = [n for n in files() if not verified(open(os.path.join(journal, n), 'rb').read())]
print('retired=%d journal_files_left=%d unverified_left=%d' % (len(bad), len(files()), len(left)))
"""

JOURNAL_RETIRE_SCRIPT = r"""set -uo pipefail
fail() { echo "failed:$1"; exit 0; }
J=$(docker volume inspect --format '{{.Mountpoint}}' __VOLUME__) || fail volume
S=$(docker volume inspect --format '{{.Mountpoint}}' __SECRETS__) || fail secrets
install -d -m 0700 __BACKUPS__
python3 - "$J" "$S/security-journal-key" "__BACKUPS__/journal-retired-$(date -u +%Y%m%dT%H%M%SZ)" <<'PY' || fail retire
__RETIRE_PY__
PY
"""

EDGE_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; exit 0; }
# A fresh edge can reopen its scopes before `up --wait` sees it healthy, so the request instant is the start of
# reconciliation (rehearsal 2 measured -0.4 s from the healthy instant).
[ "__MODE__" = stop ] || echo "edge_start_requested_at=$(date -u +%s.%N)"
case "__MODE__" in
  stop) $C stop --timeout 25 edge >/dev/null 2>&1 || fail stop; echo "edge_stopped_at=$(date -u +%s.%N)"; exit 0 ;;
  fenced) MAPS_RECOVERY_MODE=fenced $C up --detach --no-deps --force-recreate --wait --wait-timeout 300 edge >/dev/null 2>&1 || fail start ;;
  normal) MAPS_RECOVERY_MODE= $C up --detach --no-deps --force-recreate --wait --wait-timeout 300 edge >/dev/null 2>&1 || fail start ;;
esac
echo "edge_mode=$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' $($C ps -q edge) | sed -n 's/^MAPS_RECOVERY_MODE=//p')"
echo "edge_started_at=$(date -u +%s.%N)"
"""

# The approval goes to the volume the edge already reads its settings from, owned by the edge's user (deploy/install-secrets.sh).
# Only this start names it: a later `fenced` or `normal` start ignores the file.
APPROVAL_FILE = '/run/maps/recovery-approval.json'
EDGE_APPROVED_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
fail() { echo "failed:$1"; exit 0; }
image=$(docker inspect --format '{{.Config.Image}}' $($C ps -q database))
sent=$(sha256sum < "__APPROVAL__" | cut -c1-64); [ -s "__APPROVAL__" ] || fail approval_missing
placed=$(docker run --rm -i --network none --user 0:0 --entrypoint sh -v __SECRETS__:/e "$image" -c 'umask 077; f=/e/recovery-approval.json
  cat > $f.tmp && chown 65532:65532 $f.tmp && chmod 0400 $f.tmp && mv -f $f.tmp $f && sha256sum < $f | cut -c1-64' < "__APPROVAL__" 2>/dev/null) || fail place
[ "$placed" = "$sent" ] || fail place
echo "edge_start_requested_at=$(date -u +%s.%N)"
MAPS_RECOVERY_MODE=fenced MAPS_RECOVERY_APPROVER='__APPROVER__' MAPS_RECOVERY_APPROVAL_FILE=__APPROVAL_FILE__ \
  $C up --detach --no-deps --force-recreate --wait --wait-timeout 300 edge >/dev/null 2>&1 || fail start
settings=$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' $($C ps -q edge))
echo "edge_mode=$(printf '%s\n' "$settings" | sed -n 's/^MAPS_RECOVERY_MODE=//p' | sort -u)"
echo "edge_approval=$(printf '%s\n' "$settings" | sed -n 's/^MAPS_RECOVERY_APPROVAL_FILE=//p' | sort -u)"
echo "edge_started_at=$(date -u +%s.%N)"
"""

# Only the fixed recovery event names and their fixed fields leave the VM: never a request line, identity or resource.
# The edge logs with slog's default text format; --timestamps adds docker's RFC 3339 instant in front.
SCOPES_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
$C logs --no-color --no-log-prefix --timestamps --since __SINCE__ edge 2>/dev/null | grep -E ' recovery_(scope_opened|reconcile_failed|reconcile_unavailable) ' |
  python3 -c '
import json, re, sys
for line in sys.stdin:
    event = re.search(r" (recovery_[a-z_]+) ", line).group(1)
    fields = dict(re.findall(r"\b(stage|mode|scope|attempt|elapsed_ms|error_kind)=([A-Za-z0-9_.-]+)", line))
    print("event=" + json.dumps(dict(fields, time=line.split(" ", 1)[0], msg=event), sort_keys=True))
'
echo "logs_read=yes"
"""


# Revoke events of one area: replaying the journal twice must leave exactly one (no duplicate, no resurrection).
EVENTS_SCRIPT = r"""set -uo pipefail
C="__COMPOSE__"
n=$(printf '%s\n' "SELECT count(*) FROM spatial.permission_events WHERE resource_id='__AREA__' AND operation='revoke'" |
  $C exec -T database psql -X -q -At -U maps_bootstrap -d maps) || { echo failed:query; exit 0; }
echo "revoke_events=$n"
"""

VM_FOLDER = '/opt/maps/p15-recovery'
SCOPE_LABELS = ('variant-b', 'variant-b-approved', 'variant-a', 'variant-a-repeat')
PROBE_LABELS = ('t0', 't1', 'variant-b', 'variant-b-approved', 'variant-a-early', 'variant-a-preloss', 'variant-a-fresh', 'variant-a-repeat', 'normal')


def drill_config(config, bounds, compose):
    """load_users' VM config plus the drill's actors, state and the public immutable paths frozen in bounds.json."""
    sys.path.insert(0, str(ROOT/'scripts/performance'))
    import load_users
    base = load_users.vm_config(config, compose)
    return dict(base, owner=bounds['actors']['owner'], viewer=bounds['actors']['viewer'], public_paths=bounds['public_paths'],
                drill_state_dir=f'{VM_FOLDER}/state')


def probe_checks(payload, command):
    if payload.get('error_kind'):
        return {'answered': False}
    if command == 'seed':
        return {'answered': True, 'seeded': bool(payload.get('area'))}
    if command == 'revoke':
        return {'answered': True, 'acknowledged': bool((payload.get('acknowledged') or {}).get('event_id')),
                'viewer_refused_after': payload.get('viewer_after_revoke') == 404}
    return {'answered': True, 'probed': bool(payload.get('probes'))}


def render(script, **values):
    for key, value in values.items():
        script = script.replace(f'__{key.upper()}__', str(value))
    left = re.search(r'__[A-Z_]+__', script)
    if left:
        raise ValueError('unrendered placeholder: ' + left.group(0))
    return script


def lines(text):
    """Named lines into a dict; repeated `failed:` and `event=` lines are kept as lists."""
    values, failed, events = {}, [], []
    for line in text.splitlines():
        if line.startswith('failed:'):
            failed.append(line.split(':', 1)[1])
        elif line.startswith('event='):
            events.append(json.loads(line.split('=', 1)[1]))
        elif '=' in line:
            for part in line.split(' '):
                if '=' in part:
                    key, _, value = part.partition('=')
                    values[key] = value
    return values, failed, events


def instant(values, key):
    try:
        return float(values[key])
    except (KeyError, ValueError):
        return None


def restore_checks(text, name):
    """The in-place restore passed only if the named dump was verified and restored, every stage ran in order, and the
    edge came back fenced (never normal) after the database was restored."""
    values, failed, _ = lines(text)
    order = [instant(values, k) for k in ('restore_started_at', 'writers_stopped_at', 'dropped_at', 'restored_at', 'invalidated_at', 'finished_at')]
    return {
        'no_failed_stage': not failed,
        'backup_verified': values.get('backup') == name and bool(re.fullmatch(r'[0-9a-f]{64}', values.get('sha256', ''))),
        'stages_in_order': None not in order and order == sorted(order),
        'schema_restored': values.get('schema_version', '').isdigit() and int(values['schema_version']) > 0,
        'old_credentials_ended': values.get('sessions_left') == '0' and values.get('worker_credentials_left') == '0',
        'edge_left_stopped': values.get('edge_running') == '0',
    }


def restore_timing(text):
    values, _, _ = lines(text)
    start, restored = instant(values, 'restore_started_at'), instant(values, 'restored_at')
    return dict(restore_started_at=start, database_restored_s=None if None in (start, restored) else round(restored - start, 3),
                martin_restarts=(values.get('martin_restarts_before'), values.get('martin_restarts_after')))


def journal_checks(text, action):
    values, failed, _ = lines(text)
    named = bool(JOURNAL_NAME.match(values.get('journal', ''))) and bool(re.fullmatch(r'[0-9a-f]{64}', values.get('sha256', '')))
    if action == 'aside':
        return {'no_failed_stage': not failed, 'journal_kept': named, 'volume_emptied': values.get('journal_files_left') == '0'}
    # A copy that is not the whole history may hold no file at all; one that is has its register.
    whole, files = values.get('whole'), values.get('journal_files', '')
    return {'no_failed_stage': not failed, 'journal_kept': named,
            'journal_restored': files.isdigit() and (whole == 'yes' and int(files) > 0 or whole == 'no')}


def retire_checks(text):
    """Retire passed if nothing failed, every moved file is kept in a named folder with its checksums, and every file
    left in the volume verifies with the current key."""
    values, failed, _ = lines(text)
    retired = int(values['retired']) if values.get('retired', '').isdigit() else None
    return {'no_failed_stage': not failed,
            'retired_kept': retired == 0 or retired is not None and bool(re.fullmatch(r'journal-retired-[0-9]{8}T[0-9]{6}Z', values.get('retired_dir', ''))),
            'remaining_verify': values.get('unverified_left') == '0' and values.get('journal_files_left', '0').isdigit()
            and int(values.get('journal_files_left', '0')) > 0}


def edge_checks(text, mode):
    values, failed, _ = lines(text)
    if mode == 'stop':
        return {'no_failed_stage': not failed, 'edge_stopped': instant(values, 'edge_stopped_at') is not None}
    checks = {'no_failed_stage': not failed, 'edge_mode': values.get('edge_mode', '') == ('' if mode == 'normal' else 'fenced')
              and 'edge_mode' in values}
    # A server whose Compose file does not know the setting yet would start without the approval.
    return dict(checks, edge_has_approval=values.get('edge_approval') == APPROVAL_FILE) if mode == 'approved' else checks


def scope_summary(text):
    """Per scope: when it opened (first event), by history or reapproval, and the failure kinds seen before; whether every scope opened."""
    values, _, events = lines(text)
    opened, modes, failures = {}, {}, {}
    for event in events:
        scope = event.get('scope') or 'none'
        if event.get('msg') == 'recovery_scope_opened':
            opened.setdefault(scope, event.get('time'))
            modes.setdefault(scope, set()).add(event.get('mode'))
        else:
            failures.setdefault(scope, set()).add(event.get('error_kind') or 'unknown')
    return dict(logs_read=values.get('logs_read') == 'yes', opened=opened, all_opened=len(opened) == SCOPES,
                none_opened=not opened, modes={k: sorted(map(str, v)) for k, v in modes.items()}, failure_kinds={k: sorted(v) for k, v in failures.items()})


def receipt(run, step, payload):
    folder = EVIDENCE/run
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/f'{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}-{step}.json'
    path.write_text(json.dumps(dict(run=run, step=step, **payload), indent=1, sort_keys=True) + '\n')
    return path


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='action', required=True)
    r = sub.add_parser('restore')
    r.add_argument('name')
    r.add_argument('--confirm', required=True)
    r.add_argument('run')
    r.add_argument('--again', action='store_true')
    j = sub.add_parser('journal')
    j.add_argument('mode', choices=('aside', 'back', 'retire'))
    j.add_argument('rest', nargs='+')
    j.add_argument('--again', action='store_true')
    e = sub.add_parser('edge')
    e.add_argument('mode', choices=('stop', 'fenced', 'approved', 'normal'))
    e.add_argument('label', choices=SCOPE_LABELS + ('normal',))
    e.add_argument('run')
    e.add_argument('--approval', type=Path)
    s = sub.add_parser('scopes')
    s.add_argument('since', type=int)
    s.add_argument('label', choices=SCOPE_LABELS)
    s.add_argument('run')
    i = sub.add_parser('incident')
    i.add_argument('run')
    p = sub.add_parser('probe')
    p.add_argument('command', choices=('seed', 'revoke', 'matrix'))
    p.add_argument('label', choices=PROBE_LABELS)
    p.add_argument('run')
    p.add_argument('--fresh', action='store_true')
    v = sub.add_parser('events')
    v.add_argument('area')
    v.add_argument('label', choices=('once', 'repeat'))
    v.add_argument('run')
    args = parser.parse_args(argv)
    if args.action == 'restore':
        if args.confirm != CONFIRM:
            parser.error(f'restore replaces the live Maps database: pass --confirm {CONFIRM}')
        if not DUMP_NAME.match(args.name):
            parser.error('restore needs a backup name maps-<UTC>.dump kept on the VM')
    if args.action == 'edge' and (args.mode == 'approved') != (args.approval is not None):
        parser.error('edge approved needs --approval FILE, and no other mode takes one')
    if args.action == 'journal':
        want = 2 if args.mode == 'back' else 1
        if args.again and args.mode != 'aside':
            parser.error('only journal aside takes --again')
        if len(args.rest) != want or (args.mode == 'back' and not JOURNAL_NAME.match(args.rest[0])):
            parser.error('journal aside RUN [--again] | journal retire RUN | journal back journal-aside-<UTC>.tar RUN')
    if args.action == 'events' and not re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', args.area):
        parser.error('events needs an area UUID')
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z', (args.rest[-1] if args.action == 'journal' else args.run)):
        parser.error('RUN is a UTC stamp YYYYMMDDTHHMMSSZ')
    return args


def main(argv=None):
    args = parse(argv)
    if args.action == 'incident':
        # The declared incident start (T2): RTO and the incident-to-restore-point loss are measured from here.
        path = receipt(args.run, 'incident', dict(checks={'declared': True}, at=time.time()))
        print(json.dumps(dict(step='incident', ok=True, receipt=str(path.relative_to(ROOT)))))
        return 0
    import operate
    import remote
    import stack
    target = remote.load_target()
    volume = f'{stack.PROJECT}_security_journal'
    common = dict(compose=stack.COMPOSE, backups=stack.BACKUPS)
    if args.action == 'restore':
        script = render(RESTORE_SCRIPT, name=args.name, writers=' '.join(WRITERS), data_writers=' '.join(w for w in WRITERS if w != 'edge'),
                        version=operate.VERSION_SQL, invalidate=INVALIDATE_SQL, left=LEFT_SQL, **common)
        text = remote.run(target, script, 'recovery_restore', 'in_place', root=True, timeout=3600, retain_stderr=False)
        checks, run, step = restore_checks(text, args.name), args.run, 'restore-again' if args.again else 'restore'
        payload = dict(checks=checks, backup=args.name, timing=restore_timing(text))
    elif args.action == 'journal' and args.mode == 'retire':
        script = render(JOURNAL_RETIRE_SCRIPT.replace('__RETIRE_PY__', RETIRE_PY), volume=volume, secrets=f'{stack.PROJECT}_edge_secrets', **common)
        text = remote.run(target, script, 'recovery_journal', 'retire', root=True, timeout=300, retain_stderr=False)
        values = lines(text)[0]
        checks, run, step = retire_checks(text), args.rest[-1], 'journal-retire'
        payload = dict(checks=checks, retired_dir=values.get('retired_dir'), counts={k: values.get(k) for k in
                       ('journal_files', 'unverified', 'retired', 'journal_files_left', 'unverified_left', 'unverified_with_mutations')})
    elif args.action == 'journal':
        name = args.rest[0] if args.mode == 'back' else ''
        script = render(JOURNAL_BACK_SCRIPT if args.mode == 'back' else JOURNAL_ASIDE_SCRIPT, volume=volume, **(dict(name=name) if name else {}), **common)
        text = remote.run(target, script, 'recovery_journal', args.mode, root=True, timeout=600, retain_stderr=False)
        checks, run, step = journal_checks(text, args.mode), args.rest[-1], f'journal-{args.mode}'+('-again' if args.again else '')
        payload = dict(checks=checks, **{k: lines(text)[0].get(k) for k in ('journal', 'sha256', *(('whole',) if args.mode == 'back' else ()))})
    elif args.action == 'edge' and args.mode == 'approved':
        import reapprove
        approver, approval = reapprove.public_key(reapprove.APPROVER), args.approval.read_bytes()
        sent = f'{VM_FOLDER}/recovery-approval.json'
        remote.send_bytes(target, sent, approval, mode='0600')
        script = render(EDGE_APPROVED_SCRIPT, compose=stack.COMPOSE, secrets=f'{stack.PROJECT}_edge_secrets', approval=sent, approver=approver,
                        approval_file=APPROVAL_FILE)
        text = remote.run(target, script, 'recovery_edge', 'approved', root=True, timeout=600, retain_stderr=False)
        checks, run, step = edge_checks(text, 'approved'), args.run, f'edge-approved-{args.label}'
        payload = dict(checks=checks, at=lines(text)[0].get('edge_started_at'), requested_at=lines(text)[0].get('edge_start_requested_at'),
                       **reapprove.summary(approval))
    elif args.action == 'edge':
        text = remote.run(target, render(EDGE_SCRIPT, mode=args.mode, compose=stack.COMPOSE), 'recovery_edge', args.mode, root=True,
                          timeout=600, retain_stderr=False)
        checks, run, step = edge_checks(text, args.mode), args.run, f'edge-{args.mode}-{args.label}'
        payload = dict(checks=checks, at=lines(text)[0].get('edge_started_at') or lines(text)[0].get('edge_stopped_at'),
                       requested_at=lines(text)[0].get('edge_start_requested_at'))
    elif args.action == 'probe':
        import base64
        sys.path.insert(0, str(ROOT/'scripts/performance'))
        import load_users
        bounds = json.loads(BOUNDS.read_text())
        for name in ('app_sign_in.py', 'load_users_vm.py'):
            remote.send_bytes(target, f'{VM_FOLDER}/{name}', (ROOT/'scripts/performance'/name).read_bytes(), mode='0700')
        remote.send_bytes(target, f'{VM_FOLDER}/drill_vm.py', (ROOT/'scripts/recovery/drill_vm.py').read_bytes(), mode='0700')
        spec = base64.b64encode(json.dumps(drill_config(stack.load_config(), bounds, stack.COMPOSE)).encode()).decode()
        text = remote.run(target, f"python3 {VM_FOLDER}/drill_vm.py {args.command} '{spec}' {'--fresh' if args.fresh else ''}; echo VM_EXIT=$?\n",
                          'recovery_probe', args.command, root=True, timeout=900, retain_stderr=False)
        payload = load_users.checked_output(text, (bounds['actors']['owner'], bounds['actors']['viewer']))
        checks, run, step = probe_checks(payload, args.command), args.run, f'probe-{args.command}-{args.label}'
        payload = dict(checks=checks, label=args.label, result=payload)
    elif args.action == 'events':
        text = remote.run(target, render(EVENTS_SCRIPT, area=args.area, compose=stack.COMPOSE), 'recovery_events', 'count', root=True,
                          timeout=300, retain_stderr=False)
        values, failed, _ = lines(text)
        checks, run, step = {'counted': not failed and values.get('revoke_events', '').isdigit()}, args.run, f'events-{args.label}'
        payload = dict(checks=checks, revoke_events=int(values['revoke_events']) if checks['counted'] else None)
    else:
        text = remote.run(target, render(SCOPES_SCRIPT, since=args.since, compose=stack.COMPOSE), 'recovery_scopes', 'logs',
                          root=True, timeout=300, retain_stderr=False)
        summary = scope_summary(text)
        checks, run, step = {'logs_read': summary['logs_read']}, args.run, f'scopes-{args.label}'
        payload = dict(checks=checks, summary=summary)
    payload['failed'] = lines(text)[1]
    path = receipt(run, step, payload)
    ok = all(checks.values())
    print(json.dumps(dict(step=step, ok=ok, checks=checks, receipt=str(path.relative_to(ROOT))), sort_keys=True))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
