"""The staging restore drill's steps (scripts/recovery/staging_restore.py) and its VM probe (scripts/recovery/drill_vm.py).
No test contacts the VM: rendered scripts are inspected, and the named-line checks are fed recorded shapes."""
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/recovery'))
sys.path.insert(0, str(ROOT/'scripts/performance'))
import drill_vm  # noqa: E402
import staging_restore as sr  # noqa: E402

spec = importlib.util.spec_from_file_location('p15_recovery_record', ROOT/'execution/maps-priority/p15-recovery-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

GOOD = """restore_started_at=100.0
backup=maps-20261217T170000Z.dump sha256=%s
martin_restarts_before=0
writers_stopped_at=101.0
dropped_at=102.0
restored_at=140.0
sessions_left=0 worker_credentials_left=0
invalidated_at=141.0
schema_version=57
edge_running=0
martin_restarts_after=0
finished_at=150.0
""" % ('a' * 64)


def rendered():
    return sr.render(sr.RESTORE_SCRIPT, compose='C', backups='/b', name='maps-20261217T170000Z.dump', writers='edge spatial routing',
                     data_writers='spatial routing', version='SELECT 1',
                     invalidate=sr.INVALIDATE_SQL, left=sr.LEFT_SQL)


class RestoreScript(unittest.TestCase):
    def test_writers_stop_before_the_drop_and_the_dump_is_verified_first(self):
        script = rendered()
        order = [script.index(s) for s in ('sha256sum -c', '.backup.lock', 'fail other_run_active',
                                           'stop --timeout 25 edge spatial routing',
                                           'DROP DATABASE IF EXISTS maps WITH (FORCE)', 'pg_restore', 'up --detach --no-deps --no-recreate')]
        self.assertEqual(order, sorted(order))
        self.assertIn('--create --exit-on-error', script)

    def test_restored_sessions_and_worker_credentials_end_before_any_service_starts(self):
        script = rendered()
        order = [script.index(s) for s in ('pg_restore', 'DELETE FROM platform.browser_identity_relays', 'SET revoked=true',
                                           'fail invalidate_credentials', 'up --detach --no-deps --no-recreate')]
        self.assertEqual(order, sorted(order))
        name = 'maps-20261217T170000Z.dump'
        for left in ('sessions_left=1 worker_credentials_left=0', 'sessions_left=0 worker_credentials_left=1', ''):
            self.assertFalse(sr.restore_checks(GOOD.replace('sessions_left=0 worker_credentials_left=0', left), name)['old_credentials_ended'])

    def test_the_edge_is_never_started_by_the_restore(self):
        script = rendered()
        self.assertNotIn('MAPS_RECOVERY_MODE', script)
        self.assertNotRegex(script, r'up [^\n]*\bedge\b')

    def test_a_load_run_on_the_vm_refuses_the_restore(self):
        self.assertIn('label=maps.p14-oracle', rendered())
        self.assertIn('label=maps.p13-oracle', rendered())

    def test_journal_steps_run_in_an_image_with_a_shell(self):
        # The edge image is distroless; the first staging rehearsal's set-aside failed in it (18 Dec 2026).
        for script in (sr.JOURNAL_ASIDE_SCRIPT, sr.JOURNAL_BACK_SCRIPT):
            self.assertIn('$($C ps -q database)', script)
            self.assertNotIn('ps -aq edge)', script)

    def test_only_the_last_copy_taken_aside_comes_back_as_the_whole_history(self):
        import os, subprocess, tempfile
        def case(marker='journal-aside-2.tar', name='journal-aside-2.tar', since={}):
            with tempfile.TemporaryDirectory() as tmp:
                j, b, copy = Path(tmp, 'j'), Path(tmp, 'b'), Path(tmp, 'copy')
                for d in (j, b, copy):
                    d.mkdir()
                (copy/'register.json').write_text('{"changes":3,"lost":[]}'); (copy/'edge-1.jsonl').write_text('changes')
                subprocess.run(['tar', '-C', str(copy), '-cf', str(b/name), '.'], check=True)
                for n, text in {**({'aside': marker+'\n'} if marker else {}), **since}.items():
                    (j/n).write_text(text)
                script = sr.JOURNAL_BACK_SH.replace('/j', str(j)).replace('/b/', f'{b}/')
                out = subprocess.run(['sh', '-c', script, 'sh', name], capture_output=True, text=True, check=True).stdout
                return out.strip(), sorted(os.listdir(j))
        whole, not_whole = ('whole=yes', ['edge-1.jsonl', 'register.json']), ('whole=no', ['edge-1.jsonl'])
        fresh = {'register.json': '{"schema_version":1,"changes":0,"lost":[]}'}
        self.assertEqual(case(), whole)
        self.assertEqual(case(since=fresh), whole)  # the edge started fenced meanwhile and recorded nothing
        self.assertEqual(case(marker=None), not_whole)  # a new host, or a copy put back before
        self.assertEqual(case(marker='journal-aside-3.tar'), not_whole)  # taken aside again since
        self.assertEqual(case(name='journal-2.tar'), not_whole)  # an hourly copy
        self.assertEqual(case(since={**fresh, 'edge-4.jsonl': 'newer'}), not_whole)
        self.assertEqual(case(since={'register.json': '{"schema_version":1,"changes":1,"lost":["edge-4"]}'}), not_whole)
        # A copy that does not unpack fails the step and leaves no register.
        self.assertIn("-c '" + sr.JOURNAL_BACK_SH, sr.JOURNAL_BACK_SCRIPT)
        self.assertNotIn("'", sr.JOURNAL_BACK_SH)
        self.assertLess(sr.JOURNAL_ASIDE_SCRIPT.index('find /j -mindepth 1 -delete'), sr.JOURNAL_ASIDE_SCRIPT.index('echo $name > /j/aside'))

    def test_retire_moves_only_unverifiable_genesis_files_and_keeps_them(self):
        import hashlib, hmac, subprocess, tempfile
        def line(key, instance, n, kind, entry=None):
            row = {'schema_version': 1, 'instance': instance, 'sequence': n, 'previous_sha256': '', 'kind': kind,
                   'recorded_at': '2026-12-01T09:02:57Z'}
            if entry is not None:
                row['entry'] = entry
            row['mac'] = ''
            body = json.dumps(row, separators=(',', ':')).encode()
            return body.replace(b'"mac":""', b'"mac":"' + hmac.new(key, body, hashlib.sha256).hexdigest().encode() + b'"') + b'\n'
        old, new = b'o' * 32, b'n' * 32
        with tempfile.TemporaryDirectory() as tmp:
            j, dest = Path(tmp, 'j'), Path(tmp, 'b', 'journal-retired-20261218T110000Z')
            j.mkdir(); dest.parent.mkdir(); Path(tmp, 'key').write_bytes(new)
            (j/'aaaa.jsonl').write_bytes(line(old, 'aaaa', 1, 'genesis'))
            (j/'register.json').write_text('{}')  # not a file of changes: never moved
            (j/'bbbb.jsonl').write_bytes(line(new, 'bbbb', 1, 'genesis') + line(new, 'bbbb', 2, 'mutation', {'k': 1}))
            run = lambda: subprocess.run([sys.executable, '-c', sr.RETIRE_PY, str(j), str(Path(tmp, 'key')), str(dest)],
                                         capture_output=True, text=True, check=True).stdout
            out = run()
            self.assertEqual(sr.retire_checks(out), {'no_failed_stage': True, 'retired_kept': True, 'remaining_verify': True})
            self.assertEqual(sorted(p.name for p in j.iterdir()), ['bbbb.jsonl', 'register.json'])
            self.assertEqual((dest/'aaaa.jsonl').read_bytes(), line(old, 'aaaa', 1, 'genesis'))
            self.assertIn('aaaa.jsonl', (dest/'SHA256SUMS').read_text())
            # An unverifiable file that holds a mutation is never moved, and nothing else moves with it.
            (j/'cccc.jsonl').write_bytes(line(old, 'cccc', 1, 'genesis') + line(old, 'cccc', 2, 'mutation', {'k': 2}))
            (j/'dddd.jsonl').write_bytes(line(old, 'dddd', 1, 'genesis'))
            out = run()
            self.assertIn('failed:mutation_unverified', out)
            self.assertFalse(sr.retire_checks(out)['no_failed_stage'])
            self.assertEqual(sorted(p.name for p in j.iterdir()), ['bbbb.jsonl', 'cccc.jsonl', 'dddd.jsonl', 'register.json'])

    def test_unrendered_placeholders_are_refused(self):
        with self.assertRaisesRegex(ValueError, '__NAME__'):
            sr.render(sr.RESTORE_SCRIPT, compose='C', backups='/b')

    def test_restore_checks(self):
        name = 'maps-20261217T170000Z.dump'
        self.assertEqual(set(sr.restore_checks(GOOD, name).values()), {True})
        self.assertEqual(sr.restore_timing(GOOD)['database_restored_s'], 40.0)
        for broken, check in ((GOOD + 'failed:drop\n', 'no_failed_stage'), (GOOD.replace('edge_running=0', 'edge_running=1'), 'edge_left_stopped'),
                              (GOOD.replace('dropped_at=102.0', 'dropped_at=99.0'), 'stages_in_order'),
                              (GOOD.replace('restored_at=140.0\n', ''), 'stages_in_order'),
                              (GOOD.replace('schema_version=57', 'schema_version='), 'schema_restored')):
            with self.subTest(check=check):
                self.assertFalse(sr.restore_checks(broken, name)[check])
        self.assertFalse(sr.restore_checks(GOOD, 'maps-20261217T170001Z.dump')['backup_verified'])

    def test_journal_edge_and_scope_checks(self):
        sha = 'b' * 64
        self.assertEqual(set(sr.journal_checks(f'journal=journal-aside-20261217T170000Z.tar sha256={sha}\njournal_files_left=0\n', 'aside').values()), {True})
        self.assertFalse(sr.journal_checks(f'journal=journal-20261217T170000Z.tar sha256={sha}\njournal_files_left=2\n', 'aside')['volume_emptied'])
        for whole, files, ok in (('yes', 2, True), ('yes', 0, False), ('no', 1, True), ('no', 0, True), ('', 2, False)):
            text = f'journal=journal-20261217T170000Z.tar sha256={sha}\nwhole={whole}\njournal_files={files}\n'
            self.assertIs(sr.journal_checks(text, 'back')['journal_restored'], ok, text)
        self.assertTrue(sr.edge_checks('edge_mode=fenced\nedge_started_at=1\n', 'fenced')['edge_mode'])
        self.assertFalse(sr.edge_checks('edge_mode=\nedge_started_at=1\n', 'fenced')['edge_mode'])
        self.assertTrue(sr.edge_checks('edge_mode=\nedge_started_at=1\n', 'normal')['edge_mode'])
        self.assertFalse(sr.edge_checks('edge_started_at=1\n', 'normal')['edge_mode'])
        approved = f'edge_mode=fenced\nedge_approval={sr.APPROVAL_FILE}\nedge_started_at=1\n'
        self.assertEqual(set(sr.edge_checks(approved, 'approved').values()), {True})
        self.assertFalse(sr.edge_checks(approved.replace(sr.APPROVAL_FILE, ''), 'approved')['edge_has_approval'])
        self.assertFalse(sr.edge_checks(approved.replace('=fenced', '='), 'approved')['edge_mode'])
        events = ''.join('event=' + json.dumps(dict(msg='recovery_scope_opened', scope=s, mode='reapproval', time='2026-12-17T17:00:0%dZ' % i)) + '\n'
                         for i, s in enumerate(('areas', 'jobs', 'roads', 'controls')))
        failed = 'event=' + json.dumps(dict(msg='recovery_reconcile_failed', scope='areas', error_kind='journal_coverage')) + '\n'
        summary = sr.scope_summary(failed + events + 'logs_read=yes\n')
        self.assertTrue(summary['all_opened'] and summary['logs_read'])
        self.assertEqual(summary['modes'], {s: ['reapproval'] for s in ('areas', 'jobs', 'roads', 'controls')})
        self.assertEqual(summary['failure_kinds'], {'areas': ['journal_coverage']})
        self.assertTrue(sr.scope_summary(failed + 'logs_read=yes\n')['none_opened'])
        three = ''.join(events.splitlines(keepends=True)[:3])
        self.assertFalse(sr.scope_summary(three + 'logs_read=yes\n')['all_opened'])
        self.assertFalse(sr.scope_summary(events)['logs_read'])

    def test_the_scope_script_prints_only_fixed_fields(self):
        script = sr.render(sr.SCOPES_SCRIPT, compose='C', since=1)
        self.assertIn('(stage|mode|scope|attempt|elapsed_ms|error_kind)', script)
        self.assertNotIn('operation', script.split('fields = ')[1].split('\n')[0])

    def test_cli_refuses_without_the_confirmation_and_names(self):
        for argv in (['restore', 'maps-20261217T170000Z.dump', '--confirm', 'yes', '20261217T170000Z'],
                     ['restore', 'latest', '--confirm', sr.CONFIRM, '20261217T170000Z'],
                     ['journal', 'back', 'journal.tar', '20261217T170000Z'],
                     ['events', 'not-a-uuid', 'once', '20261217T170000Z'],
                     ['edge', 'approved', 'variant-b', '20261217T170000Z'],
                     ['edge', 'fenced', 'variant-b', '20261217T170000Z', '--approval', 'x'],
                     ['edge', 'fenced', 'variant-b', 'today']):
            with self.subTest(argv=argv), self.assertRaises(SystemExit):
                sr.parse(argv)
        self.assertEqual(sr.parse(['restore', 'maps-20261217T170000Z.dump', '--confirm', sr.CONFIRM, '20261217T170000Z']).name,
                         'maps-20261217T170000Z.dump')

    def test_every_recorded_step_can_be_written_by_the_cli(self):
        steps = {'incident', 'restore', 'restore-again', 'journal-aside', 'journal-aside-again', 'journal-back'}
        steps |= {f'edge-{m}-{l}' for m in ('stop', 'fenced', 'approved', 'normal') for l in sr.SCOPE_LABELS + ('normal',)}
        steps |= {f'scopes-{l}' for l in sr.SCOPE_LABELS} | {'events-once', 'events-repeat'}
        steps |= {f'probe-{c}-{l}' for c in ('seed', 'revoke', 'matrix') for l in sr.PROBE_LABELS}
        self.assertEqual(set(record.REQUIRED) - steps, set())

    def test_probe_checks(self):
        self.assertFalse(sr.probe_checks({'error_kind': 'maps_unreachable'}, 'matrix')['answered'])
        self.assertFalse(sr.probe_checks({'acknowledged': {'event_id': 'e'}, 'viewer_after_revoke': 200}, 'revoke')['viewer_refused_after'])
        self.assertTrue(sr.probe_checks({'acknowledged': {'event_id': 'e'}, 'viewer_after_revoke': 404}, 'revoke')['viewer_refused_after'])


class Probe(unittest.TestCase):
    def test_reduce_keeps_status_code_leak_and_validator_only(self):
        reduced = drill_vm.reduce(503, {'etag': '"x"'}, json.dumps({'error': {'code': 'RECOVERY_SECURITY_FENCED', 'message': 'CANARY-1'}}).encode(), ['CANARY-1'])
        self.assertEqual(reduced, dict(status=503, code='RECOVERY_SECURITY_FENCED', leaks=True, etag=True))
        self.assertEqual(drill_vm.reduce(404, {}, b'not json', ['CANARY-1']), dict(status=404, code=None, leaks=False, etag=False))
        self.assertIsNone(drill_vm.reduce(503, {}, json.dumps({'code': 'RECOVERY_SECURITY_FENCED'}).encode(), [])['code'])

    def test_the_probe_covers_every_protected_path_the_recorder_judges(self):
        self.assertEqual(set(drill_vm.protected_paths('a', 't')), set(record.PROTECTED))
        for name, (role, path) in drill_vm.protected_paths('a', 't').items():
            self.assertEqual(role, name.split('_')[0])
            self.assertTrue(path.startswith('/api/v1/'))

    def test_drill_sign_ins_spend_the_shared_budget_and_join_the_cleanup_registry(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as folder:
            config = dict(state_dir=folder)
            subject = iter(['s-489', 's-489', 's-other'])
            fake = lambda edge, config, user, steps: drill_vm.vm.Session(user, drill_vm.vm.Cookies(), subject=next(subject))  # noqa: E731
            with mock.patch.object(drill_vm.vm, 'sign_in', fake):
                drill_vm.signed_in(None, config, 489, [], now=lambda: 1000.0)
                shared = drill_vm.vm.State(folder)
                self.assertEqual(shared.read('subjects.json', {}), {'489': 's-489'})
                self.assertEqual(shared.read('sign-ins.json', []), [1000.0])
                drill_vm.signed_in(None, config, 489, [], now=lambda: 1001.0)
                with self.assertRaisesRegex(drill_vm.vm.Failure, 'subject_changed'):
                    drill_vm.signed_in(None, config, 489, [], now=lambda: 1002.0)
                shared.write('sign-ins.json', [1000.0] * drill_vm.vm.SIGN_IN_BUDGET)
                with self.assertRaisesRegex(drill_vm.vm.Failure, 'sign_in_budget'):
                    drill_vm.signed_in(None, config, 490, [], now=lambda: 1003.0)

    def test_the_drill_never_shares_a_load_run_user(self):
        bounds = json.loads((ROOT/'execution/maps-priority/p15-recovery-oracle/bounds.json').read_text())
        actors = set(bounds['actors'].values())
        self.assertEqual(len(actors), 2)
        self.assertTrue(actors <= set(range(481, 491)))  # inside load_users' registry, so its cleanup removes the drill's data
        import load_users
        self.assertFalse(actors & set(load_users.WRITE_LOADS['P14-T005'][1]))


if __name__ == '__main__':
    unittest.main()
