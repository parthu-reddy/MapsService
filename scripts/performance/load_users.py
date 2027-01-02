#!/usr/bin/env python3
"""P14-T005 Phase 2: the signed-in load users on Oracle staging.

    python3 scripts/performance/load_users.py sign-in [--fresh]  # bind → OTP → Dev OTP lookup → login → session CSRF
    python3 scripts/performance/load_users.py approve            # editor actor rows for the signed-in load users
    python3 scripts/performance/load_users.py smoke              # create/read/update/note/relations per user, then cleanup
    python3 scripts/performance/load_users.py cleanup            # delete every row the load users own; prove 0 remain

Plan: execution/maps-priority/p14-t005-oracle/Phase2_LoadUsers/. Load users are seeded Dev customers (user decision,
14 Dec 2026; DECISIONS D13). Everything runs on the VM (scripts/performance/load_users_vm.py, uploaded each time):
sign-in from the VM's loopback to Caddy, approve and cleanup through the database container as the owner role. The VM
prints one JSON line without phone numbers, OTPs, cookies, CSRF tokens or raw subjects; this side refuses any output that
still holds a load user's phone (`secret_in_output`), runs the browser's validators on the smoke's live answers
(web_private_check.mjs, CP-095) and keeps a receipt under evidence/P14/P14-T005/load-users/. No body is kept, only
its SHA-256. Exit 0 only when the command fully passed.
"""
import argparse
import base64
import datetime
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'scripts/performance'))
import load_users_vm as vm  # noqa: E402
import remote  # noqa: E402

# D13: seeded Dev customers from the top of the generator's 1..500 range (away from the low numbers people use by hand;
# Phase 10's live sign-in used another one). P14-T004 E5 extended the six to ten: the relay allows 60 writes per actor
# per calendar minute, and the source smoke's 5 writes/s over ten users is 30 a minute each.
USERS = tuple(range(481, 491))
# The signed-in writes each P14 procedure puts on its users (writes plus relations per second, users): P14-T005 takes the
# first six (D13), P14-T004 all ten (E5). p14_oracle's tests compare these with its procedures.
WRITE_LOADS = {'P14-T005': (2, USERS[:6]), 'P14-T004': (5, USERS)}
PER_USER_WRITE_LIMIT_PER_MINUTE = 40
VM_FOLDER = '/opt/maps/p14-t005'
VM_SCRIPT = f'{VM_FOLDER}/load_users_vm.py'
STATE_DIR = f'{VM_FOLDER}/load-users'
ORIGIN_CERT = '/opt/maps/runtime/private/origin.crt'
APP_BASE = 'https://labouffe.in'
EVIDENCE = ROOT/'evidence/P14/P14-T005/load-users'
CHECKER = ROOT/'scripts/performance/web_private_check.mjs'
SMOKE_CHECKS = ('create_a', 'create_b', 'read_a', 'update_a', 'note', 'read_note', 'relations')


def writes_per_user_per_minute():
    return {procedure: rate * 60 / len(users) for procedure, (rate, users) in WRITE_LOADS.items()}


def vm_config(config, compose):
    return dict(host=config['public_hostname'], origin='https://' + config['public_hostname'], issuer=config['identity']['authority'],
                app_base=APP_BASE, ca_file=ORIGIN_CERT, users=list(USERS), state_dir=STATE_DIR, compose=compose, connect='127.0.0.1')


def phones(users=USERS):
    return [vm.phone(u) for u in users]


def contains_phone(data, users=USERS):
    """True when a load user's phone stands alone in data (str or bytes), with or without +91/91 in front. Digits on either
    side, or a decimal point before, make it part of another number: P14 run 20261215T012935Z refused a shard's response
    rows because a float's digits held a phone-shaped run."""
    text = data.decode('latin-1') if isinstance(data, bytes) else data
    numbers = '|'.join(re.escape(number) for number in phones(users))
    return re.search(r'(?<![0-9.])(?:\+?91)?(?:' + numbers + r')(?![0-9])', text) is not None


def checked_output(text, users=USERS):
    """The VM's JSON line, or a refusal when any load user's phone is in it (the VM already refuses its own secrets)."""
    if contains_phone(text, users):
        return dict(error_kind='secret_in_output')
    lines = [line for line in text.splitlines() if line.startswith('{')]
    try:
        return json.loads(lines[-1])
    except (IndexError, ValueError):
        return dict(error_kind='vm_output_unreadable')


def send_programs(target):
    """The program of the VM and the sign-in helper it imports from its own folder."""
    for name in ('app_sign_in.py', 'load_users_vm.py'):
        remote.send_bytes(target, f'{VM_FOLDER}/{name}', (ROOT/'scripts/performance'/name).read_bytes(), mode='0700')


def run_vm(command, extra=()):
    import stack
    target = remote.load_target()
    send_programs(target)
    spec = base64.b64encode(json.dumps(vm_config(stack.load_config(), stack.COMPOSE)).encode()).decode()
    # The VM prints its JSON line and exits 1 on a failed command. The shell reports that exit on its own line and ends 0,
    # so a failed command still returns its JSON line instead of only a remote_failed.
    try:
        text = remote.run(target, f"python3 {VM_SCRIPT} {command} '{spec}' {' '.join(extra)}; echo \"VM_EXIT=$?\"\n", 'load_users',
                          command, timeout=900, root=True, retain_stderr=False)
    except remote.RemoteError as failure:
        return dict(command=command, error_kind='remote_' + failure.kind)
    payload = checked_output(text)
    if 'VM_EXIT=' not in text:
        payload['error_kind'] = payload.get('error_kind') or 'vm_exit_missing'
    return payload


def browser_verdicts(bodies, node='node'):
    """Run the browser's own validators on the live bodies: {'area 0': True, ...}."""
    done = subprocess.run([node, str(CHECKER)], input=json.dumps(bodies), capture_output=True, text=True, timeout=120)
    verdicts = {}
    for line in done.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[0] in ('accepted', 'refused'):
            verdicts[f'{parts[1]} {parts[2]}'] = parts[0] == 'accepted'
    expected = len(bodies.get('areas', [])) + len(bodies.get('metadata', [])) + len(bodies.get('relations', []))
    return verdicts if done.returncode == 0 and len(verdicts) == expected else dict(checker_failed=False)


def evaluate_smoke(payload, bodies, verdicts, users=USERS):
    """(passed, assertions) for a smoke payload (its bodies already taken out) and the browser verdicts on them."""
    rows = {row.get('user'): row for row in payload.get('users') or []}
    a = {'no_error': payload.get('error_kind') is None,
         'every_user_ran': sorted(rows) == sorted(users)}
    for user in users:
        checks = (rows.get(user) or {}).get('checks') or {}
        a[f'user_{user}_replies_correct'] = all(checks.get(name) is True for name in SMOKE_CHECKS)
    a['browser_accepts_every_reply'] = bool(verdicts) and all(verdicts.values()) \
        and len(bodies.get('areas') or []) == 4 * len(users) and len(bodies.get('metadata') or []) == len(users) \
        and len(bodies.get('relations') or []) == len(users)
    removed = payload.get('cleanup') or {}
    a['cleanup_left_zero'] = removed.get('ok') is True and bool(removed.get('remaining')) \
        and all(n == 0 for n in removed['remaining'].values())
    return all(a.values()), a


def digest_bodies(bodies):
    """Only hashes of the live bodies go into evidence."""
    return {kind: [hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest() for b in items] for kind, items in bodies.items()}


def receipt(command, payload):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE/f"{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{command}.json"
    text = json.dumps(payload, indent=2, sort_keys=True) + '\n'
    if any(number in text for number in phones()):
        raise SystemExit('secret_in_output')
    path.write_text(text)
    return str(path.relative_to(ROOT))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('command', choices=('sign-in', 'approve', 'smoke', 'cleanup'))
    parser.add_argument('--fresh', action='store_true', help='sign-in: sign every user in again even when a session is valid')
    args = parser.parse_args(argv)
    payload = run_vm(args.command, ('--fresh',) if args.fresh else ())
    passed = payload.get('error_kind') is None
    if args.command == 'smoke':
        bodies = payload.pop('bodies', None) or {}
        verdicts = browser_verdicts(bodies) if bodies else {}
        passed, assertions = evaluate_smoke(payload, bodies, verdicts)
        payload.update(browser_verdicts=verdicts, body_sha256=digest_bodies(bodies), assertions=assertions)
    elif args.command == 'approve':
        passed = passed and (payload.get('approve') or {}).get('ok') is True
    elif args.command == 'cleanup':
        passed = passed and (payload.get('cleanup') or {}).get('ok') is True
    payload.update(passed=passed, load_users=list(USERS), writes_per_user_per_minute=writes_per_user_per_minute())
    path = receipt(args.command, payload)
    print(json.dumps(dict(command=args.command, passed=passed, error_kind=payload.get('error_kind'), receipt=path,
                          **({'assertions': payload['assertions']} if 'assertions' in payload else {})), indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
