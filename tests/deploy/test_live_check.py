"""The read-only check of a deployed edge (scripts/recovery/live_check.py), against a made-up journal and answers."""
import hashlib
import hmac
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/recovery'))
import live_check  # noqa: E402

KEY = bytes(range(32))


def signed(row):
    body = json.dumps(dict(row, mac=''), separators=(',', ':')).encode()
    return body.replace(b'"mac":""', b'"mac":"'+hmac.new(KEY, body, hashlib.sha256).hexdigest().encode()+b'"'), hashlib.sha256(body).hexdigest()


def file(register, changes):
    lines, previous = [], ''
    for n in range(1, changes+2):
        row = dict(schema_version=1, instance='a', sequence=n, previous_sha256=previous, kind='genesis' if n == 1 else 'mutation')
        if register and n == 1:
            row['register'] = register
        line, previous = signed(row)
        lines.append(line)
    return lines


class Journal(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.dir = Path(held.name)/'journal'
        self.dir.mkdir()
        (Path(held.name)/'key').write_bytes(KEY)
        self.lines = file('r1', 2)
        self.put('new', self.lines)
        self.put('old', file('', 3))
        self.register(dict(new=dict(sequence=3, mac=json.loads(self.lines[-1])['mac'])))

    def put(self, name, lines):
        (self.dir/f'{name}.jsonl').write_bytes(b''.join(line+b'\n' for line in lines))

    def register(self, positions, **more):
        row = dict(schema_version=1, register='r1', since='2026-12-24T08:00:00Z', changes=2, lost=[], approval_sha256='', positions=positions)
        (self.dir/'register.json').write_bytes(signed(row | more)[0]+b'\n')

    def survey(self):
        text = subprocess.run([sys.executable, '-c', live_check.JOURNAL_PY, self.dir, self.dir.parent/'key'], capture_output=True, text=True, check=True).stdout
        return live_check.read(text)['journal']

    def test_whole_journal_agrees(self):
        found = self.survey()
        self.assertEqual([found[k] for k in ('register', 'files', 'recorded_changes', 'files_from_before_the_register', 'unverified', 'disagree', 'losses', 'foreign_files')],
                         ['valid', 2, 5, 1, 0, 0, 0, 0])

    def test_every_disagreement_is_counted(self):
        self.put('new', self.lines[:-1])
        self.assertEqual(self.survey()['disagree'], 1)
        (self.dir/'new.jsonl').unlink()
        self.assertEqual(self.survey()['disagree'], 1)
        self.put('new', [self.lines[0], self.lines[1].replace(b'mutation', b'mutatiom'), self.lines[2]])
        self.assertEqual(self.survey()['unverified'], 1)
        self.put('new', self.lines)
        self.register({})  # a file of this register with two changes that it does not name
        self.assertEqual(self.survey()['disagree'], 1)

    def test_a_changed_register_is_not_valid(self):
        path = self.dir/'register.json'
        path.write_bytes(path.read_bytes().replace(b'"changes":2', b'"changes":3'))
        self.assertEqual(self.survey()['register'], 'altered')
        path.unlink()
        self.assertEqual(self.survey()['register'], 'absent')


class Answer(unittest.TestCase):
    def setUp(self):
        self.good = dict(edge=dict(state='running', restarts=0, oom_killed=False), recovery_mode='', approval_file='', log=dict(notable=[]), folder='65532:65532 700', failed=[],
                         journal=dict(register='valid', since='2026-12-24T08:00:00.5Z', losses=0, unverified=0, disagree=0, foreign_files=0),
                         permissions=dict(spatial=dict(newest='2026-12-24T09:00:00.1'), routing=dict(newest=None)))

    def test_healthy_edge_passes_and_each_fault_fails(self):
        self.assertTrue(live_check.judge(self.good)['passed'])
        row = dict(level='ERROR', msg='security_journal_unusable', error_kind='journal_integrity', lines=1)
        for fault in (dict(edge=dict(state='running', restarts=1, oom_killed=False)), dict(recovery_mode='fenced'), dict(approval_file='/x'), dict(log=None), dict(log=dict(notable=[row])),
                      dict(folder='0:0 755'), dict(failed=['database']), dict(permissions=''), dict(journal=None), dict(journal=self.good['journal'] | dict(disagree=1)), dict(journal=self.good['journal'] | dict(losses=1))):
            self.assertFalse(live_check.judge(self.good | fault)['passed'], fault)

    def test_a_recovery_run_needs_a_change_newer_than_the_register_in_each_ledger_that_has_any(self):
        ready = lambda **p: live_check.judge(self.good | dict(permissions=self.good['permissions'] | p))['ready_for_recovery_run']  # noqa: E731
        self.assertTrue(ready())
        self.assertFalse(ready(routing=dict(newest='2026-12-24T07:59:59')))
        self.assertFalse(live_check.judge(self.good | dict(permissions=''))['ready_for_recovery_run'])


class Log(unittest.TestCase):
    def test_warnings_are_counted_with_their_times_and_no_text_of_theirs(self):
        lines = [dict(time='2026-12-24T16:32:46.1Z', level='WARN', msg='status_unavailable', error_kind='timeout'), dict(time='2026-12-24T16:40:00Z', level='WARN', msg='status_unavailable', error_kind='timeout'),
                 dict(time='someone', level='ERROR', msg='failed for someone@example.test', error_kind='x y'), dict(time='2026-12-24T16:41:00Z', level='INFO', msg='http_request')]
        text = subprocess.run([sys.executable, '-c', live_check.LOG_PY], input=''.join(json.dumps(x)+'\n' for x in lines)+'plain\n', capture_output=True, text=True, check=True).stdout
        self.assertNotIn('someone', text)
        found = live_check.read(text)['log']
        self.assertEqual((found['lines'], [(r['msg'], r['lines'], r['first'], r['last']) for r in found['notable']]),
                         (5, [('other', 1, None, None), ('status_unavailable', 2, '2026-12-24T16:32:46', '2026-12-24T16:40:00'), ('-', 1, None, None)]))


class Script(unittest.TestCase):
    def test_the_programs_and_the_query_survive_the_shell(self):
        text = live_check.script('compose', 'project', 'sha256:'+'0'*64)
        self.assertNotRegex(text, r'__[A-Z_]+__')
        self.assertEqual(subprocess.run(['bash', '-n'], input=text, text=True, capture_output=True).returncode, 0)
        begin = text.index("printf '%s\\n' '")
        self.assertEqual(subprocess.run(['bash', '-c', text[begin:text.index(' | $C exec')]], capture_output=True, text=True).stdout, live_check.SQL+'\n')

    def test_it_only_reads(self):
        self.assertNotRegex(live_check.SCRIPT+live_check.JOURNAL_PY, r"\$C (up|stop|restart|rm|run)|docker (run|rm|stop|start|restart|kill)|\btee\b|'w'|'a'|os\.(remove|rename|mkdir)")
        self.assertTrue(live_check.SQL.startswith('BEGIN READ ONLY;'))


if __name__ == '__main__':
    unittest.main()
