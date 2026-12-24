"""The administrator's approval (scripts/recovery/reapprove.py): what is planned, what may be signed and by whom, and that the
edge reads exactly this file. Every key here is made for the test and thrown away. No test contacts Docker or the VM."""
import base64
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/recovery'))
import reapprove as ra  # noqa: E402
import staging_restore as sr  # noqa: E402

NOW = datetime(2026, 12, 24, 6, 0, tzinfo=timezone.utc)
# Signed once with a throwaway key; internal/securityrecovery/reapprove_test.go loads the same file.
CONTRACT = ROOT/'internal/securityrecovery/testdata/approval.json'
OWNER, VIEWER = {'issuer': 'https://identity.test/maps', 'subject': 'owner'}, {'issuer': 'https://identity.test/maps', 'subject': 'viewer'}


def ledgers():
    note = dict(schema='routing', id='72000000-0000-4000-8000-000000000001', kind='metadata', revision=3, name='Waßer & "Straße"', by=OWNER)
    grant = dict(schema='spatial', id='71000000-0000-4000-8000-000000000001', kind='area', revision=2, name='Home', grantee=VIEWER, permissions=['read', 'export'], by=OWNER)
    return {s: dict(ledger=dict(events=n, sha256=c * 64), accounts=[dict(OWNER, schema=s, role='publisher')], items=[item])
            for s, n, c, item in (('spatial', 7, 'a', grant), ('routing', 4, 'b', note))}


REGISTER = [dict(kind='genesis', mac='register-mac'), dict(kind='position', file='aaaa', mac='1'), dict(kind='loss', file='bbbb', mac='loss-mac'),
            dict(kind='position', file='aaaa', mac='2')]


def answer(value, register=REGISTER):
    parts = dict(plan=json.dumps(value), register=''.join(json.dumps(r)+'\n' for r in register)+'{"kind":"loss","fi')
    return ''.join(f'{k}={base64.b64encode(v.encode()).decode()}\n' for k, v in parts.items())


def plan(*decisions):
    out = ra.read_plan(answer(ledgers()))
    for item, decision in zip(out['items'], decisions):
        item['decision'] = decision
    return out


class Plan(unittest.TestCase):
    def test_everything_is_set_to_close_until_the_administrator_says_keep(self):
        got = plan()
        self.assertEqual([(i['schema'], i['decision'], i['closable'], i['name']) for i in got['items']],
                         [('spatial', 'close', True, 'Home'), ('routing', 'close', True, 'Waßer & "Straße"')])
        self.assertEqual(got['ledgers'], {'spatial': dict(events=7, sha256='a' * 64), 'routing': dict(events=4, sha256='b' * 64)})
        self.assertEqual([a['schema'] for a in got['accounts']], ['spatial', 'routing'])

    def test_the_plan_names_the_state_of_its_journal(self):
        for register, state, lost in ((REGISTER[:2], 'register-mac', []), (REGISTER, 'loss-mac', ['bbbb']),
                                      ([*REGISTER, dict(kind='gap', mac='gap-mac'), dict(kind='reapproved', mac='4')], 'gap-mac', [])):
            got = ra.read_plan(answer(ledgers(), register))
            self.assertEqual((got['journal'], got['lost']), (state, lost))
        with self.assertRaisesRegex(ra.Refused, 'start the edge fenced once'):
            ra.read_plan(answer(ledgers(), []))

    def test_an_unread_ledger_is_not_an_empty_plan(self):
        whole = answer(ledgers())
        for text in ('failed:query\n', '', 'plan=\n', *(whole.replace(f'{k}=', 'other=') for k in ('plan', 'register'))):
            with self.assertRaisesRegex(ra.Refused, 'not read'):
                ra.read_plan(text)

    def test_the_plan_script_refuses_an_edge_that_serves_normally(self):
        """The real script with stand-ins for docker and Compose."""
        with tempfile.TemporaryDirectory() as folder:
            def run(mode, exit_code=0, journal='printf r'):
                for name, body in (('compose', f'case "$1" in ps) echo edge-1;; exec) grep -q "json_build_object(.spatial." || exit 9; printf \'{{"a": "b c"}}\\n\'; exit {exit_code};; esac'),
                                   ('docker', f'case "$*" in *"cat /j/register.jsonl"*) {journal};; *) printf "PATH=/\\nMAPS_RECOVERY_MODE={mode}\\n";; esac')):
                    Path(folder, name).write_text(f'#!/bin/sh\n{body}\n')
                    Path(folder, name).chmod(0o755)
                script = sr.render(ra.PLAN_SCRIPT, compose='compose', volume='journal', plan_sql=ra.PLAN_SQL)
                done = subprocess.run(['bash', '-s'], input=script, capture_output=True, text=True, env={'PATH': f'{folder}:/usr/bin:/bin'})
                self.assertEqual((done.returncode, done.stderr), (0, ''))
                return sr.lines(done.stdout)
            values, failed, _ = run('fenced')
            self.assertEqual((json.loads(base64.b64decode(values['plan'])), failed), ({'a': 'b c'}, []))
            self.assertEqual(base64.b64decode(values['register']), b'r')
            self.assertEqual(run('fenced', journal='exit 1')[1], ['journal_missing'])
            self.assertEqual(run('')[1], ['edge_not_fenced'])
            self.assertEqual(run('fenced', 3)[1], ['query'])

    def test_the_ledger_digest_is_the_edges_own_expression(self):
        source = (ROOT/'internal/securityrecovery/reapprove.go').read_text()
        expression = "encode(sha256(convert_to(COALESCE(string_agg(id::text,',' ORDER BY recorded_at,id),''),'UTF8')),'hex')"
        self.assertIn(expression, source)
        self.assertEqual(ra.PLAN_SQL.count(expression), 2)


class Sign(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def key(self, name, kind='ed25519'):
        subprocess.run(['ssh-keygen', '-q', '-t', kind, '-N', '', '-C', 'throwaway test key', '-f', str(self.dir/name)], check=True, capture_output=True)
        return self.dir/name

    def test_the_signed_text_is_what_the_edge_reads(self):
        """One file for both languages: this statement is byte for byte the one the Go test loads."""
        self.assertEqual(ra.statement(plan('close', 'keep'), NOW), json.loads(CONTRACT.read_text())['statement'])

    def test_a_decision_is_needed_for_every_item(self):
        for decision in ('', 'Keep', None):
            with self.assertRaisesRegex(ra.Refused, 'must be "keep" or "close"'):
                ra.statement(plan(decision), NOW)

    def test_an_item_nobody_can_close_is_refused_before_signing(self):
        value = ledgers()
        value['spatial']['items'][0]['by'] = None
        got = ra.read_plan(answer(value))
        self.assertFalse(got['items'][0]['closable'])
        with self.assertRaisesRegex(ra.Refused, 'cannot be closed'):
            ra.statement(got, NOW)
        got['items'][0]['decision'] = 'keep'
        self.assertIn('"by":{"issuer":"","subject":""}', ra.statement(got, NOW))

    def test_only_the_approvers_key_signs(self):
        mine, other = self.key('mine'), self.key('other')
        text = ra.statement(plan('close', 'keep'), NOW)
        signed = ra.sign(text, mine, ra.public_key(mine.with_suffix('.pub')))
        self.assertEqual(json.loads(signed)['statement'], text)
        self.assertEqual({k: v for k, v in ra.summary(signed).items() if k != 'approval_sha256'}, dict(kept=1, closed=1))
        with self.assertRaisesRegex(ra.Refused, "not the approver's key"):
            ra.sign(text, other, ra.public_key(mine.with_suffix('.pub')))

    def test_the_public_key_is_one_ed25519_key_the_user_provided(self):
        with self.assertRaisesRegex(ra.Refused, 'the user provides'):
            ra.public_key(self.dir/'missing.pub')
        two = self.dir/'two.pub'
        two.write_text(self.key('a').with_suffix('.pub').read_text()*2)
        for path in (two, self.key('rsa', 'rsa').with_suffix('.pub'), self.key('private')):
            with self.assertRaisesRegex(ra.Refused, 'not one ssh-ed25519'):
                ra.public_key(path)
        self.assertRegex(ra.public_key(self.dir/'a.pub'), r"^ssh-ed25519 [A-Za-z0-9+/=]+$")  # it goes into a shell command: no comment

    def test_the_command_writes_a_private_file_and_prints_no_signature(self):
        key, path, out = self.key('mine'), self.dir/'plan.json', io.StringIO()
        ra.private(path, json.dumps(plan('close', 'keep')))
        with mock.patch.object(ra, 'APPROVER', key.with_suffix('.pub')), contextlib.redirect_stdout(out):
            self.assertEqual(ra.main(['sign', str(path), '--key', str(key)]), 0)
        approval = self.dir/'approval.json'
        self.assertEqual((approval.stat().st_mode & 0o777, path.stat().st_mode & 0o777), (0o600, 0o600))
        self.assertNotIn('SSH SIGNATURE', out.getvalue())
        self.assertIn('area Home: viewer (read, export)', out.getvalue())
        with mock.patch.object(ra, 'APPROVER', self.dir/'missing.pub'), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ra.main(['sign', str(path), '--key', str(key)]), 1)


class EdgeStep(unittest.TestCase):
    def test_the_approval_reaches_the_edges_volume_before_the_start_that_names_it(self):
        """The real script with stand-ins: the file arrives whole, and a copy that differs starts nothing."""
        with tempfile.TemporaryDirectory() as folder:
            approval, log = Path(folder, 'approval.json'), Path(folder, 'log')
            approval.write_text('{"statement": "x"}\n')
            def run(damage=''):
                log.write_text('')
                for name, body in (('compose', f'case "$1" in ps) echo c1;; up) env | grep ^MAPS_RECOVERY >> {log};; esac'),
                                   ('docker', f'case "$1" in run) (cat; printf "{damage}") | sha256sum | cut -c1-64;; '
                                              f'*) case "$3" in *Env*) cat {log};; *) echo image;; esac;; esac')):
                    Path(folder, name).write_text(f'#!/bin/sh\n{body}\n')
                    Path(folder, name).chmod(0o755)
                script = sr.render(sr.EDGE_APPROVED_SCRIPT, compose='compose', secrets='volume', approval=approval, approver='ssh-ed25519 AAAA', approval_file=sr.APPROVAL_FILE)
                done = subprocess.run(['bash', '-s'], input=script, capture_output=True, text=True, env={'PATH': f'{folder}:/usr/bin:/bin:/sbin'})
                self.assertEqual((done.returncode, done.stderr), (0, ''))
                return done.stdout
            self.assertEqual(set(sr.edge_checks(run(), 'approved').values()), {True})
            self.assertEqual(sorted(log.read_text().splitlines()), [f'MAPS_RECOVERY_APPROVAL_FILE={sr.APPROVAL_FILE}', 'MAPS_RECOVERY_APPROVER=ssh-ed25519 AAAA', 'MAPS_RECOVERY_MODE=fenced'])
            self.assertIn('failed:place', run('damaged'))
            self.assertEqual(log.read_text(), '')
            approval.write_text('')
            self.assertIn('failed:approval_missing', run())

    def test_the_edge_reads_the_file_the_step_places(self):
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['edge']
        self.assertIn('edge_secrets:/run/maps:ro', compose['volumes'])
        self.assertEqual(sr.APPROVAL_FILE, '/run/maps/recovery-approval.json')
        for name in ('MAPS_RECOVERY_APPROVER', 'MAPS_RECOVERY_APPROVAL_FILE'):
            self.assertEqual(compose['environment'][name], '${%s:-}' % name)
            self.assertIn(f'os.Getenv("{name}")', (ROOT/'cmd/maps-edge/recovery.go').read_text())


class Drill(unittest.TestCase):
    def test_the_drill_closes_exactly_what_was_lost_and_keeps_the_rest(self):
        import isolated_drill
        from types import SimpleNamespace as Is
        note = dict(schema='spatial', id='area-note', kind='metadata', revision=2, name='n', by=OWNER)
        value = ledgers()
        area = value['spatial']['items'][0]
        value['spatial']['items'] += [dict(area, grantee=dict(OWNER, subject='leaver')), note]
        world = Is(area=area['id'], viewer=Is(subject='viewer'), leaver=Is(subject='leaver'), area_note=dict(id='area-note'),
                   road_note=dict(id=value['routing']['items'][0]['id']))
        got = ra.read_plan(answer(value))
        self.assertEqual(isolated_drill.decide(got, world), 3)
        self.assertEqual([i['decision'] for i in got['items']], ['close', 'keep', 'close', 'close'])
        with self.assertRaisesRegex(isolated_drill.Failed, 'must close everything'):
            isolated_drill.decide(got, world)
        got = ra.read_plan(answer(ledgers()))
        with self.assertRaisesRegex(isolated_drill.Failed, 'does not list what is open'):
            isolated_drill.decide(got, world)


if __name__ == '__main__':
    unittest.main()
