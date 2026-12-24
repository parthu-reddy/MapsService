"""The staging restore drill's recorder (execution/maps-priority/p15-recovery-oracle/record.py): each gate fails on its
own defect, and the run is never `passed` while a required capability or decision is missing."""
import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('p15_recovery_record', ROOT/'execution/maps-priority/p15-recovery-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

T0 = 1_766_000_000.0          # seed
BACKUP = 'maps-20251217T193325Z.dump'   # 1_766_000_005
BACKUP_AT = 1_766_000_005.0
ACK = BACKUP_AT + 30
INCIDENT = BACKUP_AT + 60
FENCED = record.FENCED


def iso(epoch):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat().replace('+00:00', 'Z')


def probes(kind):
    fence = dict(status=503, code=FENCED, leaks=False, etag=False)
    if kind == 'fenced':
        out = {n: dict(fence) for n in record.PROTECTED}
    elif kind == 'ended':
        out = {n: dict(status=401, code='SIGN_IN_REQUIRED', leaks=False, etag=False) for n in record.PROTECTED}
    else:
        out = dict(viewer_area=dict(status=404, code='NOT_FOUND', leaks=False, etag=False),
                   viewer_export=dict(status=404, code='NOT_FOUND', leaks=False, etag=False),
                   owner_area=dict(status=200, code=None, leaks=True, etag=True),
                   owner_export=dict(status=200, code=None, leaks=True, etag=True),
                   viewer_search=dict(status=200, code=None, leaks=False, etag=False),
                   owner_search=dict(status=200, code=None, leaks=True, etag=False))
    out.update(public_tile=dict(status=200, bytes=10), public_style=dict(status=200, bytes=10),
               viewer_session=dict(authenticated=False, same_subject=False))
    return out


def scopes(opened_at=None, kinds=None, mode='history'):
    opened = {s: iso(opened_at + i) for i, s in enumerate(('areas', 'jobs', 'roads', 'controls'))} if opened_at else {}
    return dict(logs_read=True, opened=opened, all_opened=len(opened) == 4, none_opened=not opened, modes={s: [mode] for s in opened},
                failure_kinds=kinds or {})


def passing():
    a_start = INCIDENT + 1000
    return {
        'probe-seed-t0': dict(checks=dict(answered=True, seeded=True), result=dict(area='a', seeded_at=T0)),
        'probe-revoke-t1': dict(checks=dict(answered=True, acknowledged=True, viewer_refused_after=True),
                                result=dict(acknowledged=dict(event_id='e1', acknowledged_at=ACK), viewer_after_revoke=404)),
        'incident': dict(checks=dict(declared=True), at=INCIDENT),
        'restore': dict(checks=dict(no_failed_stage=True, backup_verified=True, stages_in_order=True, schema_restored=True, old_credentials_ended=True, edge_left_stopped=True),
                        backup=BACKUP, timing=dict(restore_started_at=INCIDENT + 5, database_restored_s=40.0)),
        'journal-aside': dict(checks=dict(no_failed_stage=True, journal_kept=True, volume_emptied=True)),
        'edge-fenced-variant-b': dict(checks=dict(no_failed_stage=True, edge_mode=True), at=str(INCIDENT + 100)),
        'probe-matrix-variant-b': dict(checks=dict(answered=True, probed=True), label='variant-b', result=dict(at=INCIDENT + 200, probes=probes('fenced'))),
        'scopes-variant-b': dict(checks=dict(logs_read=True), summary=scopes(kinds={'areas': ['journal_coverage']})),
        'edge-approved-variant-b': dict(checks=dict(no_failed_stage=True, edge_mode=True, edge_has_approval=True), requested_at=str(a_start + 300),
                                        at=str(a_start + 303), approval_sha256='c' * 64, kept=4, closed=1),
        'scopes-variant-b-approved': dict(checks=dict(logs_read=True), summary=scopes(a_start + 305, mode='reapproval')),
        'probe-matrix-variant-b-approved': dict(checks=dict(answered=True, probed=True), result=dict(at=a_start + 400, fresh=True, probes=probes('current'))),
        'restore-again': dict(checks=dict(no_failed_stage=True, backup_verified=True, edge_left_stopped=True), backup=BACKUP),
        'journal-aside-again': dict(checks=dict(no_failed_stage=True, journal_kept=True, volume_emptied=True)),
        'edge-fenced-variant-b-approved': dict(checks=dict(no_failed_stage=True, edge_mode=True), at=str(a_start + 200)),
        'journal-back': dict(checks=dict(no_failed_stage=True, journal_kept=True, journal_restored=True), whole='yes'),
        'edge-fenced-variant-a': dict(checks=dict(no_failed_stage=True, edge_mode=True), at=str(a_start + 3), requested_at=str(a_start)),
        'scopes-variant-a': dict(checks=dict(logs_read=True), summary=scopes(a_start + 6)),
        'probe-matrix-variant-a-preloss': dict(checks=dict(answered=True, probed=True), result=dict(at=a_start + 30, probes=probes('ended'))),
        'probe-matrix-variant-a-fresh': dict(checks=dict(answered=True, probed=True), result=dict(at=a_start + 60, fresh=True, probes=probes('current'))),
        'events-once': dict(checks=dict(counted=True), revoke_events=1),
        'edge-stop-variant-a-repeat': dict(checks=dict(no_failed_stage=True, edge_stopped=True), at=str(a_start + 90)),
        'edge-fenced-variant-a-repeat': dict(checks=dict(no_failed_stage=True, edge_mode=True), at=str(a_start + 100)),
        'scopes-variant-a-repeat': dict(checks=dict(logs_read=True), summary=scopes(a_start + 106)),
        'events-repeat': dict(checks=dict(counted=True), revoke_events=1),
    }


class Recorder(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.bounds = json.loads((ROOT/'execution/maps-priority/p15-recovery-oracle/bounds.json').read_text())
        self.bounds['public_paths'] = {'tile': '/t', 'style': '/s'}
        self.bounds['objectives_file'] = str(self.dir/'missing.json')

    def tearDown(self):
        self.temp.cleanup()

    def judge(self, steps):
        return record.judge(steps, self.bounds)

    def states(self, steps):
        return {name: g['state'] for name, g in self.judge(steps)['gates'].items()}

    def adopt(self, rpo, rto):
        path = self.dir/'objectives.json'
        path.write_text(json.dumps(dict(status='adopted', rpo_s=rpo, rto_s=rto)))
        self.bounds['objectives_file'] = str(path)

    def test_a_clean_run_is_blocked_only_by_unadopted_objectives(self):
        verdict = self.judge(passing())
        blocked = {n for n, g in verdict['gates'].items() if g['state'] == 'blocked'}
        self.assertEqual(blocked, {'rpo_rto'})
        self.assertEqual({g['state'] for n, g in verdict['gates'].items() if n not in blocked}, {'pass'})
        self.assertEqual(verdict['result'], 'blocked')
        self.assertEqual(verdict['measured']['data_loss_window_s'], 60.0)
        # From the start request, not the healthy instant: rehearsal 2 opened every scope before `up --wait` returned.
        self.assertEqual(verdict['measured']['security_reconciliation_s'], 9.0)

    def test_adopted_objectives_are_judged(self):
        self.adopt(900, 14400)
        verdict = self.judge(passing())
        self.assertEqual(verdict['gates']['rpo_rto']['state'], 'pass')
        self.assertEqual(verdict['result'], 'passed')
        self.adopt(30, 14400)
        self.assertEqual(self.judge(passing())['gates']['rpo_rto']['state'], 'fail')

    def test_each_defect_fails_its_own_gate(self):
        cases = []
        s = passing(); s['restore']['checks']['edge_left_stopped'] = False; cases.append(('restore_in_place', s))
        s = passing(); s['probe-revoke-t1']['result']['acknowledged']['acknowledged_at'] = BACKUP_AT - 1; cases.append(('lost_security_update', s))
        s = passing(); s['probe-revoke-t1']['checks']['viewer_refused_after'] = False; cases.append(('lost_security_update', s))
        s = passing(); s['probe-matrix-variant-b']['result']['probes']['viewer_area'] = dict(status=200, code=None, leaks=True, etag=True)
        cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['probe-matrix-variant-b']['result']['probes']['owner_search']['leaks'] = True; cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['probe-matrix-variant-b']['result']['probes']['public_tile']['status'] = 503; cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['scopes-variant-b']['summary'] = scopes(INCIDENT + 150, {'areas': ['journal_coverage']}); cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['scopes-variant-b']['summary']['failure_kinds'] = {'areas': ['timeout']}; cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['probe-matrix-variant-b']['result']['at'] = INCIDENT + 130; cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['journal-aside']['checks']['volume_emptied'] = False; cases.append(('variant_b_stays_fenced', s))
        s = passing(); s['probe-matrix-variant-a-preloss']['result']['probes']['viewer_export']['status'] = 200; cases.append(('variant_a_reconciled', s))
        s = passing(); s['probe-matrix-variant-a-preloss']['result']['probes']['viewer_search']['leaks'] = True; cases.append(('variant_a_reconciled', s))
        s = passing(); s['probe-matrix-variant-a-preloss']['result']['probes']['owner_area']['status'] = 200; cases.append(('variant_a_reconciled', s))
        s = passing(); s['probe-matrix-variant-a-fresh']['result']['probes']['owner_area']['status'] = 503; cases.append(('variant_a_fresh_identities', s))
        s = passing(); s['scopes-variant-a']['summary'] = scopes(); cases.append(('variant_a_reconciled', s))
        s = passing(); s['probe-matrix-variant-a-fresh']['result']['probes']['viewer_area']['status'] = 200; cases.append(('variant_a_fresh_identities', s))
        s = passing(); s['probe-matrix-variant-a-fresh']['result']['fresh'] = False; cases.append(('variant_a_fresh_identities', s))
        s = passing(); s['events-repeat']['revoke_events'] = 2; cases.append(('replay_idempotent', s))
        s = passing(); s['events-once']['revoke_events'] = 0; cases.append(('replay_idempotent', s))
        s = passing(); s['scopes-variant-a-repeat']['summary'] = scopes(); cases.append(('replay_idempotent', s))
        s = passing(); s['restore']['checks']['old_credentials_ended'] = False; cases.append(('preloss_sessions_invalidated', s))
        s = passing(); s['probe-matrix-variant-a-preloss']['result']['probes']['viewer_session']['authenticated'] = True
        cases.append(('preloss_sessions_invalidated', s))
        s = passing(); s['journal-back']['whole'] = 'no'; cases.append(('variant_a_reconciled', s))
        approval = 'variant_b_administrator_reapproval'
        for step, change in (('edge-approved-variant-b', lambda v: v['checks'].update(edge_has_approval=False)), ('edge-approved-variant-b', lambda v: v.update(closed=0)),
                             ('scopes-variant-b-approved', lambda v: v.update(summary=scopes())),
                             ('scopes-variant-b-approved', lambda v: v['summary']['modes'].update(roads=['history'])),
                             ('probe-matrix-variant-b-approved', lambda v: v['result']['probes']['viewer_area'].update(status=200)),
                             ('probe-matrix-variant-b-approved', lambda v: v['result']['probes']['owner_area'].update(status=503)),
                             ('probe-matrix-variant-b-approved', lambda v: v['result']['probes']['public_tile'].update(status=503)),
                             ('probe-matrix-variant-b-approved', lambda v: v['result'].update(fresh=False)),
                             ('restore-again', lambda v: v['checks'].update(edge_left_stopped=False)), ('restore-again', lambda v: v.update(backup='maps-20251217T193326Z.dump')),
                             ('journal-aside-again', lambda v: v['checks'].update(volume_emptied=False)), ('edge-approved-variant-b', lambda v: v.update(requested_at=str(INCIDENT + 300)))):
            s = passing(); change(s[step]); cases.append((approval, s))
        for gate, steps in cases:
            with self.subTest(gate=gate):
                verdict = self.judge(steps)
                self.assertEqual(verdict['gates'][gate]['state'], 'fail')
                self.assertTrue(verdict['gates'][gate]['why'].startswith('not met: '))
                self.assertEqual(verdict['result'], 'failed')

    def test_a_repeated_or_missing_step_is_not_recordable(self):
        for name in ('20261217T170000Z-restore.json', '20261217T170100Z-restore.json'):
            (self.dir/name).write_text(json.dumps(passing()['restore']))
        with self.assertRaisesRegex(record.Refused, 'run twice'):
            record.load(self.dir)
        (self.dir/'20261217T170100Z-restore.json').unlink()
        with self.assertRaisesRegex(record.Refused, 'missing'):
            record.load(self.dir)

    def test_a_complete_folder_loads(self):
        for i, (step, value) in enumerate(passing().items()):
            (self.dir/f'20261217T17{i:02d}00Z-{step}.json').write_text(json.dumps(value))
        self.assertEqual(set(record.load(self.dir)), set(record.REQUIRED))

    def test_public_paths_must_be_fixed_before_a_run(self):
        self.bounds['public_paths'] = None
        with self.assertRaisesRegex(record.Refused, 'public_paths'):
            self.judge(passing())

    def test_frozen_bounds(self):
        bounds = json.loads((ROOT/'execution/maps-priority/p15-recovery-oracle/bounds.json').read_text())
        self.assertEqual((bounds['variant_b_hold_s'], bounds['session_policy']['kind']), (60, 'ended_at_restore'))
        self.assertNotIn(bounds['actors']['owner'], range(481, 489))


if __name__ == '__main__':
    unittest.main()
