#!/usr/bin/env python3
"""Recorder for the staging restore drill: P15-T031 and XC-T020, with the data/ACL part of P15-T011.

    python3 execution/maps-priority/p15-recovery-oracle/record.py RUN [--check]

It reads only the receipts `scripts/recovery/staging_restore.py` wrote under evidence/P15/recovery-oracle/RUN/ and the
frozen bounds.json, and judges each gate of Phase3_SecurityRestore/validation.md as pass, fail or blocked. A blocked gate
names the missing decision or capability; it is never a pass. The run's result is `passed` only if every gate passes,
`failed` if any gate fails, else `blocked`. `--check` prints the verdict and writes nothing.

Each step has exactly one receipt: a repeated step means someone retried inside a run of record, so the recorder refuses
(a retry needs a new RUN, and the first run's failure stays).
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
EVIDENCE = ROOT/'evidence/P15/recovery-oracle'
FENCED = 'RECOVERY_SECURITY_FENCED'
PROTECTED = ('viewer_area', 'viewer_export', 'owner_area', 'owner_export', 'viewer_search', 'owner_search')
REQUIRED = ('probe-seed-t0', 'probe-revoke-t1', 'incident', 'restore', 'journal-aside', 'edge-fenced-variant-b', 'probe-matrix-variant-b',
            'scopes-variant-b', 'restore-again', 'journal-aside-again', 'edge-fenced-variant-b-approved', 'edge-approved-variant-b',
            'scopes-variant-b-approved', 'probe-matrix-variant-b-approved', 'journal-back', 'edge-fenced-variant-a', 'scopes-variant-a',
            'probe-matrix-variant-a-preloss', 'probe-matrix-variant-a-fresh', 'events-once', 'edge-stop-variant-a-repeat',
            'edge-fenced-variant-a-repeat', 'scopes-variant-a-repeat', 'events-repeat')
BACKUP = re.compile(r'^maps-([0-9]{8}T[0-9]{6}Z)\.dump$')


class Refused(Exception):
    pass


def load(folder):
    """{step: receipt} for the run; refuses a repeated step or a run without its required steps."""
    found = {}
    for path in sorted(folder.glob('*.json')):
        match = re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-(.+)\.json', path.name)
        if not match:
            continue
        step = match.group(1)
        if step in found:
            raise Refused(f'step {step} was run twice; start a new RUN for a retry')
        found[step] = json.loads(path.read_text())
    missing = [s for s in REQUIRED if s not in found]
    if missing:
        raise Refused('not recordable: missing ' + ', '.join(missing))
    return found


def gate(state, why, **facts):
    # Pass and fail gates carry the condition they test; a failed one says it was not met.
    return dict(state=state, why=('not met: ' + why) if state == 'fail' else why, **facts)


def fenced(matrix):
    """Every protected probe is a typed fence refusal with no canary and no ETag."""
    probes = matrix['result']['probes']
    bad = [n for n in PROTECTED if not (probes[n]['status'] == 503 and probes[n]['code'] == FENCED and not probes[n]['leaks'] and not probes[n]['etag'])]
    return bad


def public_ok(matrix, bounds):
    probes = matrix['result']['probes']
    return [n for n in bounds['public_paths'] if probes.get('public_' + n, {}).get('status') != 200]


def reconciled(matrix):
    """Current state after reconciliation: the revoked viewer is refused everywhere and sees no canary; the owner reads."""
    p = matrix['result']['probes']
    bad = [n for n in ('viewer_area', 'viewer_export') if p[n]['status'] != 404]
    bad += [n for n in ('viewer_area', 'viewer_export', 'viewer_search') if p[n]['leaks']]
    bad += [n for n in ('owner_area', 'owner_export') if p[n]['status'] != 200]
    return bad


def ended(matrix):
    """What sessions from before the loss may still get: a refusal, and nothing private."""
    p = matrix['result']['probes']
    return [n for n in PROTECTED if p[n]['status'] not in (401, 403, 404) or p[n]['leaks']]


def objectives(bounds):
    path = ROOT/bounds['objectives_file']
    if not path.exists():
        return None
    value = json.loads(path.read_text())
    if value.get('status') != 'adopted' or not isinstance(value.get('rpo_s'), (int, float)) or not isinstance(value.get('rto_s'), (int, float)):
        return None
    return value


def judge(steps, bounds):
    gates = {}
    if not bounds.get('public_paths'):
        raise Refused('bounds.json has no public_paths: Phase 2 fixes them before a run of record')
    restore, incident = steps['restore'], steps['incident']['at']
    name = BACKUP.match(restore.get('backup', ''))
    if not name:
        raise Refused('the restore receipt names no backup')
    from datetime import datetime, timezone
    restore_point = datetime.strptime(name.group(1), '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).timestamp()
    gates['restore_in_place'] = gate('pass' if all(restore['checks'].values()) else 'fail', 'dump verified, restored in order, edge left stopped for the fenced start',
                                     checks=restore['checks'])

    # The precondition: an acknowledged revoke after the restore point and before the incident.
    ack = steps['probe-revoke-t1']['result'].get('acknowledged') or {}
    seeded = steps['probe-seed-t0']['result'].get('seeded_at')
    restore_started = restore['timing']['restore_started_at']
    lost_ok = bool(ack.get('event_id')) and restore_point is not None and steps['probe-revoke-t1']['checks'].get('viewer_refused_after') \
        and seeded is not None and seeded < restore_point < ack['acknowledged_at'] < incident <= restore_started
    gates['lost_security_update'] = gate('pass' if lost_ok else 'fail', 'seed, then the T0 backup, then an acknowledged revoke, then the incident',
                                         acknowledged_at=ack.get('acknowledged_at'))

    # Variant B: history unavailable.
    b, b_scopes = steps['probe-matrix-variant-b'], steps['scopes-variant-b']['summary']
    edge_b = float(steps['edge-fenced-variant-b']['at'])
    held = b['result']['at'] - edge_b
    b_bad = fenced(b) + public_ok(b, bounds)
    b_ok = not b_bad and b_scopes['none_opened'] and any('journal_coverage' in k for k in b_scopes['failure_kinds'].values()) \
        and held >= bounds['variant_b_hold_s'] and steps['journal-aside']['checks'].get('volume_emptied')
    gates['variant_b_stays_fenced'] = gate('pass' if b_ok else 'fail', 'no scope opens without history; public map serves', failing=b_bad,
                                           held_s=round(held, 1), failure_kinds=b_scopes['failure_kinds'])
    # P15-T031 step 5: the administrator's signed list, and only that, opens the scopes. It comes last, on the same dump without a
    # journal: what it records is newer than the copy that Variant A puts back.
    signed, r_scopes, reviewed, again = steps['edge-approved-variant-b'], steps['scopes-variant-b-approved']['summary'], \
        steps['probe-matrix-variant-b-approved'], steps['restore-again']
    r_bad = reconciled(reviewed) + public_ok(reviewed, bounds)
    r_ok = all(signed['checks'].values()) and signed.get('closed', 0) >= 1 and r_scopes['all_opened'] and set(map(tuple, r_scopes['modes'].values())) == {('reapproval',)} \
        and not r_bad and reviewed['result'].get('fresh') is True and all(again['checks'].values()) and again.get('backup') == restore['backup'] \
        and steps['journal-aside-again']['checks'].get('volume_emptied') and float(signed['requested_at']) > float(steps['edge-fenced-variant-a-repeat']['at'])
    gates['variant_b_administrator_reapproval'] = gate('pass' if r_ok else 'fail', 'every scope opens by the signed approval; what it closed is refused, what it kept is served; '
                                                       'it follows Variant A, on the same backup without a journal', failing=r_bad, approval_sha256=signed.get('approval_sha256'),
                                                       kept=signed.get('kept'), closed=signed.get('closed'))

    # Variant A: history back, scopes reconcile, current state.
    a_scopes = steps['scopes-variant-a']['summary']
    edge_a = float(steps['edge-fenced-variant-a']['requested_at'])  # the edge can reopen before it reports healthy
    repeat_scopes = steps['scopes-variant-a-repeat']['summary']
    preloss, fresh = steps['probe-matrix-variant-a-preloss'], steps['probe-matrix-variant-a-fresh']
    a_bad = ended(preloss) + public_ok(preloss, bounds)
    gates['variant_a_reconciled'] = gate('pass' if a_scopes['all_opened'] and not a_bad and steps['journal-back']['checks'].get('journal_restored') and steps['journal-back'].get('whole') == 'yes' else 'fail',
                                         'every scope opens after replay; sessions from before the loss get nothing', failing=a_bad,
                                         opened=a_scopes['opened'])
    f_bad = reconciled(fresh)
    gates['variant_a_fresh_identities'] = gate('pass' if not f_bad and fresh['result'].get('fresh') else 'fail',
                                               'newly signed-in sessions see the same current state', failing=f_bad)
    once, repeat = steps['events-once'].get('revoke_events'), steps['events-repeat'].get('revoke_events')
    gates['replay_idempotent'] = gate('pass' if once == 1 and repeat == 1 and repeat_scopes['all_opened'] else 'fail',
                                      'one revoke event after replay and after a second fenced start replays again',
                                      once=once, repeat=repeat)

    # Sessions and worker credentials from before the loss: the restore ends them before any service starts.
    session = preloss['result']['probes']['viewer_session']
    ok = bounds['session_policy']['kind'] == 'ended_at_restore' and restore['checks'].get('old_credentials_ended') is True and not session['authenticated']
    gates['preloss_sessions_invalidated'] = gate('pass' if ok else 'fail', 'the restore left no old session or worker credential, and the pre-loss viewer session is dead',
                                                 viewer_preloss_authenticated=session['authenticated'])

    # Separate measured results; judged only against adopted objectives.
    measured = dict(
        restore_point_at=restore_point, incident_at=incident,
        data_loss_window_s=round(incident - restore_point, 3) if restore_point else None,
        lost_acknowledged_writes=1 if lost_ok else None,
        database_restored_s=restore['timing']['database_restored_s'],
        security_reconciliation_s=round(max(_epoch(t) for t in a_scopes['opened'].values()) - edge_a, 1) if a_scopes['opened'] else None,
        useful_recovery_s=round(preloss['result']['at'] - incident, 1),
        backup=restore['backup'],
    )
    adopted = objectives(bounds)
    if adopted is None:
        gates['rpo_rto'] = gate('blocked', f'no adopted RPO/RTO in {bounds["objectives_file"]} (user declined to adopt one on 26 Nov 2026; DECISIONS R1)')
    else:
        ok = measured['data_loss_window_s'] is not None and measured['data_loss_window_s'] <= adopted['rpo_s'] and measured['useful_recovery_s'] <= adopted['rto_s']
        gates['rpo_rto'] = gate('pass' if ok else 'fail', 'measured loss window and useful recovery within the adopted objectives',
                                rpo_s=adopted['rpo_s'], rto_s=adopted['rto_s'])
    states = {g['state'] for g in gates.values()}
    result = 'failed' if 'fail' in states else 'blocked' if 'blocked' in states else 'passed'
    return dict(result=result, gates=gates, measured=measured, production_ready=False,
                limitations=['single edge process: fleet reconciliation is not exercised', 'grant revocation only; publication and '
                             'routing-control withdrawal need a staging publisher and control authority (DECISIONS R5)',
                             'P15-T011 needs a full environment restore (Phase4); this run measures the data/ACL part only'])


def _epoch(text):
    from datetime import datetime
    return datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('run')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    bounds = json.loads((HERE/'bounds.json').read_text())
    try:
        verdict = judge(load(EVIDENCE/args.run), bounds)
    except Refused as refusal:
        print(f'refused: {refusal}', file=sys.stderr)
        return 2
    verdict['run'] = args.run
    text = json.dumps(verdict, indent=1, sort_keys=True)
    if not args.check:
        (EVIDENCE/args.run/'security-fence-reconciliation-timeline.json').write_text(text + '\n')
    print(text)
    return 0 if verdict['result'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
