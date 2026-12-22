"""The Liquid Glass phase gate reports each way a phase can be incomplete. Fixtures and a fake runner only: no node, no
installed packages, no network and no git history (CP-110). The live documents are checked by the script itself."""
import contextlib
import copy
import importlib.util
import io
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('liquid_glass_ux', ROOT / 'scripts/testing/liquid_glass_ux.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

NAMES = ['inventory_complete', 'inventory_current', 'acceptance_rows_guarded', 'baseline_present']
CASES = [{'id': 'P01-T001', 'title': 'Sign in from the account panel', 'preconditions': ['A signed out visitor.'],
          'steps': ['Press the Sign in button.'], 'expected': ['The account panel names the signed in person.'],
          'evidence': ['Planned: evidence/P01/P01-T001/manifest.json']},
         {'id': 'P02-T002', 'title': 'Search for a place by its name', 'preconditions': [],
          'steps': ['Type a name/alias into search.'], 'expected': ['Results list every matching place.']}]
QUOTE_ONE = {'scenario': 'P01-T001', 'pointer': '/expected/0', 'quote': 'account panel names the signed in'}
QUOTE_TWO = {'scenario': 'P02-T002', 'pointer': '/steps/0', 'quote': 'name/alias into search'}
COMMIT = 'a' * 40


def document():
    def ui(key, target, owners=(), by_file=(), **hand):
        return {'key': key, 'file': 'a.tsx', 'component': 'A', 'element': 'button', 'role': None, 'input_type': None,
                'aria_role': 'button', 'name_source': 'text', 'name': key, 'literal': key, 'owners': list(owners),
                'owners_by_file': list(by_file), 'target': target, **hand}

    def selector(key, matches=(), owners=(), by_file=(), **hand):
        return {'key': key, 'kind': 'getByText', 'role': None, 'name': key, 'literal': key, 'exact': None,
                'files': ['a.spec.ts'], 'ui': list(matches), 'match': 'none', 'owners': list(owners),
                'owners_by_file': list(by_file), **hand}

    return {'format': 'maps-interaction-map-v2',
            'ui': [ui('u-kept', 'kept', ['P01-T001']),
                   ui('u-moved', {'component': 'Sheet', 'accessible_name': 'Search'}),
                   ui('u-removed', 'removed', ['P01-T001', 'P02-T002'],
                      reason={'text': 'Replaced by the sheet.', 'quotes': [dict(QUOTE_ONE), dict(QUOTE_TWO)]}),
                   ui('u-by-file', 'removed', by_file=['P01-T001', 'P02-T002'],
                      reason={'text': 'Decoration only.', 'quotes': [dict(QUOTE_TWO)]})],
            'selectors': [selector('s-matched', ['u-kept'], ['P01-T001']),
                          selector('s-outside', target='outside', reason={'text': 'The dashboard.'}),
                          selector('s-kept', target='kept')],
            'acceptance': [{'key': 'm', 'scenario': 'P01-T001', 'manifest': 'm', 'status': 'passed', 'basis': 'none',
                            'ui_files': [], 'spec_files': [], 'titles': []}],
            'pins': {}}


def baseline():
    return {'origin': 'https://maps.labouffe.in', 'provenance': {'git_commit': COMMIT, 'git_dirty': False}}


class Runner:
    """Answers the three commands the gate runs; each answer is (exit code, stdout, stderr) or an exception."""

    def __init__(self, node=(0, 'current', ''), validate=(0, '[]', ''), git=(0, '', '')):
        self.answers = {'node': node, 'validate': validate, 'git': git}
        self.calls = []

    def __call__(self, argv, cwd, stdin=None):
        name = 'git' if argv[0] == 'git' else 'validate' if '-e' in argv else 'node'
        self.calls.append((name, argv, stdin))
        answer = self.answers[name]
        if isinstance(answer, BaseException):
            raise answer
        return subprocess.CompletedProcess(argv, *answer)


class Gate(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.document, self.baseline, self.cases = document(), baseline(), copy.deepcopy(CASES)

    def run_gate(self, runner=None, phase='phase1'):
        (self.root / gate.PHASE1).mkdir(parents=True, exist_ok=True)
        for path, value in ((self.root / gate.MAP, self.document), (self.root / gate.BASELINE, self.baseline),
                            (self.root / gate.SCENARIOS / 'SCENARIOS-A.json',
                             None if self.cases is None else {'cases': self.cases})):
            if value is not None:
                path.write_text(value if isinstance(value, str) else json.dumps(value))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main([phase], root=self.root, run=runner or Runner())
        self.output = out.getvalue()
        return code, {m[2]: (m[1], m[3]) for m in re.finditer(r'^(PASS|FAIL) (\w+): (.*)$', self.output, re.M)}

    def assert_fails(self, check, message, runner=None):
        code, lines = self.run_gate(runner)
        self.assertEqual(code, 1, self.output)
        self.assertEqual(list(lines), NAMES, self.output)
        self.assertEqual(lines[check][0], 'FAIL', self.output)
        self.assertIn(message, lines[check][1])
        self.assertNotIn('crashed', self.output)

    def assert_passes(self):
        code, lines = self.run_gate()
        self.assertEqual((code, [state for state, _ in lines.values()]), (0, ['PASS'] * 4), self.output)

    def ui(self, key):
        return next(r for r in self.document['ui'] if r['key'] == key)

    def selector(self, key):
        return next(r for r in self.document['selectors'] if r['key'] == key)


class Good(Gate):
    def test_a_complete_phase_passes_all_four_checks(self):
        runner = Runner()
        code, lines = self.run_gate(runner)
        self.assertEqual(code, 0, self.output)
        self.assertEqual(list(lines), NAMES)
        self.assertIn('PASS: phase1, 4 of 4', self.output)
        calls = {name: (argv, stdin) for name, argv, stdin in runner.calls}
        self.assertEqual(calls['node'][0][1:3], ['scripts/testing/ui_inventory.mjs', '--check'])
        self.assertEqual(calls['node'][0][3], gate.MAP)
        self.assertIn('scripts/testing/ux_baseline.mjs', calls['validate'][0][-1])
        self.assertEqual(json.loads(calls['validate'][1]), self.baseline)
        self.assertEqual(calls['git'][0], ['git', 'cat-file', '-e', COMMIT + '^{commit}'])

    def test_the_generated_fields_are_those_of_the_inventory_script(self):
        source = (ROOT / 'scripts/testing/ui_inventory.mjs').read_text()
        block = re.search(r'const FIELDS=\{(.*?)\};', source, re.S)[1]
        written = {g: tuple(re.findall(r"'(\w+)'", names)) for g, names in re.findall(r'(\w+):\[([^\]]*)\]', block)}
        self.assertEqual(gate.FIELDS, written)


class Complete(Gate):
    def test_a_ui_row_without_a_target_fails(self):
        del self.ui('u-kept')['target']
        self.assert_fails('inventory_complete', 'ui row without a target (first: ui u-kept)')

    def test_an_unmatched_selector_without_a_target_fails(self):
        del self.selector('s-kept')['target']
        self.assert_fails('inventory_complete', 'selectors row without a target (first: selectors s-kept)')

    def test_each_misshapen_target_fails(self):
        for target in ('Kept', '', None, 3, [], {}, {'component': 'A'}, {'component': 'A', 'accessible_name': ' '},
                       {'component': '', 'accessible_name': 'B'}, {'component': 'A', 'accessible_name': 4},
                       {'component': 'A', 'accessible_name': 'B', 'role': 'button'}):
            with self.subTest(target=target):
                self.ui('u-kept')['target'] = target
                self.assert_fails('inventory_complete', 'target is not "kept"')

    def test_outside_is_only_for_selectors(self):
        self.ui('u-kept').update(target='outside', reason={'text': 'Elsewhere.'})
        self.assert_fails('inventory_complete', 'target "outside" is only for selectors')

    def test_a_matched_selector_must_not_have_a_target(self):
        self.selector('s-matched')['target'] = 'kept'
        self.assert_fails('inventory_complete', 'a selector that matches a ui row has its own target')

    def test_an_unknown_hand_made_field_fails_on_any_row(self):
        for group, key in (('ui', 'u-kept'), ('selectors', 's-kept'), ('selectors', 's-matched'), ('acceptance', 'm')):
            with self.subTest(group=group, key=key):
                self.document = document()
                next(r for r in self.document[group] if r['key'] == key)['targt'] = 'kept'
                self.assert_fails('inventory_complete', f"unknown hand-made field 'targt' (first: {group} {key})")

    def test_removed_and_outside_need_a_reason(self):
        del self.ui('u-removed')['reason']
        self.assert_fails('inventory_complete', 'target "removed" without a reason (first: ui u-removed)')
        self.document = document()
        del self.selector('s-outside')['reason']
        self.assert_fails('inventory_complete', 'target "outside" without a reason')

    def test_each_misshapen_reason_fails(self):
        for reason in ('text', None, {}, {'text': '  '}, {'text': 4}, {'text': 'x', 'note': 'y'}):
            with self.subTest(reason=reason):
                self.ui('u-kept')['reason'] = reason
                self.assert_fails('inventory_complete', 'reason is not {text, quotes}')
        for quotes in ({}, ['q'], [{'scenario': 'P01-T001', 'quote': 'x' * 20}], [{**QUOTE_ONE, 'note': 'y'}]):
            with self.subTest(quotes=quotes):
                self.ui('u-kept')['reason'] = {'text': 'x', 'quotes': quotes}
                self.assert_fails('inventory_complete', 'reason.quotes is not a list of')

    def test_empty_and_missing_groups_fail(self):
        for group in ('ui', 'selectors', 'acceptance'):
            with self.subTest(group=group):
                self.document = {**document(), group: []}
                self.assert_fails('inventory_complete', f'the {group} group is empty')
                del self.document[group]
                self.assert_fails('inventory_complete', f'the map has no {group} row list')


class Current(Gate):
    def test_a_stale_map_fails_with_a_bounded_message(self):
        self.assert_fails('inventory_current', 'exited 1: map: stale, 3 difference(s) missing ui',
                          Runner(node=(1, '', 'map: stale, 3 difference(s)\nmissing ui ' + 'k' * 5000)))
        self.assertLess(len(self.output), 1500)

    def test_missing_node_fails_rather_than_skips(self):
        self.assert_fails('inventory_current', 'node was not found', Runner(node=FileNotFoundError('node')))

    def test_a_crash_or_timeout_of_the_inventory_fails(self):
        self.assert_fails('inventory_current', 'exited -11: no output', Runner(node=(-11, '', '')))
        self.assert_fails('inventory_current', 'could not run',
                          Runner(node=subprocess.TimeoutExpired('node', 120)))


class Guarded(Gate):
    def test_a_removed_row_needs_a_quote_from_each_owner(self):
        self.ui('u-removed')['reason']['quotes'] = [QUOTE_ONE]
        self.assert_fails('acceptance_rows_guarded', 'removed without a quote from owner P02-T002 (first: ui u-removed)')

    def test_an_unmatched_removed_selector_needs_its_owners_quoted(self):
        self.selector('s-kept').update(target='removed', owners=['P01-T001'], reason={'text': 'Gone.'})
        self.assert_fails('acceptance_rows_guarded', 'removed without a quote from owner P01-T001 (first: selectors s-kept)')

    def test_owners_by_file_need_one_quote_from_one_of_them(self):
        self.assert_passes()
        self.ui('u-by-file')['reason']['quotes'] = []
        self.assert_fails('acceptance_rows_guarded', 'from any scenario in owners_by_file (first: ui u-by-file)')
        self.ui('u-by-file').update(owners_by_file=['P01-T001'], reason={'text': 'x', 'quotes': [QUOTE_TWO]})
        self.assert_fails('acceptance_rows_guarded', 'from any scenario in owners_by_file')

    def test_quotes_are_checked_on_rows_that_are_not_removed(self):
        for change, message in (
                ({'quote': 'account panel names the other person'}, 'quote is not verbatim text of P01-T001 /expected/0'),
                ({'quote': 'account panel '}, 'shorter than 15 characters'),
                ({'scenario': 'P99-T999'}, 'quote names P99-T999, which has no scenario case'),
                ({'pointer': '/expected/1'}, 'is not a string in'),
                ({'pointer': '/expected/00'}, 'is not a string in'),
                ({'pointer': '/expected'}, 'is not a string in'),
                ({'pointer': 'expected/0'}, 'is not a string in'),
                ({'pointer': '/expected/~2'}, 'is not a string in'),
                ({'pointer': '/evidence/0', 'quote': 'evidence/P01/P01-T001'}, 'is not a string in')):
            with self.subTest(change=change):
                self.ui('u-kept')['reason'] = {'text': 'x', 'quotes': [{**QUOTE_ONE, **change}]}
                self.assert_fails('acceptance_rows_guarded', message)

    def test_title_preconditions_and_escaped_pointers_are_quotable(self):
        self.ui('u-kept')['reason'] = {'text': 'x', 'quotes': [
            {'scenario': 'P01-T001', 'pointer': '/title', 'quote': 'Sign in from the account'},
            {'scenario': 'P01-T001', 'pointer': '/preconditions/0', 'quote': 'A signed out visitor.'}]}
        self.assert_passes()
        self.assertEqual(gate.resolve({'steps': {'a/b~c': 'found'}}, '/steps/a~1b~0c'), 'found')

    def test_an_owner_without_a_scenario_case_fails_and_is_named(self):
        for group, key, field in (('ui', 'u-kept', 'owners'), ('selectors', 's-matched', 'owners_by_file')):
            with self.subTest(field=field):
                self.document = document()
                next(r for r in self.document[group] if r['key'] == key)[field] = ['P77-T007']
                self.assert_fails('acceptance_rows_guarded', 'owner P77-T007 has no scenario case')

    def test_broken_scenario_files_fail(self):
        for cases, message in (([*CASES, CASES[0]], 'P01-T001 is defined twice'), ([*CASES, {}], 'a case has no id'),
                               ({}, 'no case list')):
            with self.subTest(message=message):
                self.cases = cases
                self.assert_fails('acceptance_rows_guarded', message)
        self.cases = None
        (self.root / gate.SCENARIOS / 'SCENARIOS-A.json').unlink()
        self.assert_fails('acceptance_rows_guarded', 'no SCENARIOS-*.json')


class Baseline(Gate):
    def test_a_missing_baseline_fails(self):
        self.baseline = None
        self.assert_fails('baseline_present', 'baseline.json does not exist')

    def test_schema_errors_from_validate_fail(self):
        self.assert_fails('baseline_present', '1 schema errors: / must have required property',
                          Runner(validate=(0, '["/ must have required property"]', '')))

    def test_a_validate_that_gives_no_list_fails(self):
        for answer, message in (((1, '', 'Cannot find module ajv'), 'exited 1: Cannot find module ajv'),
                                ((0, '', ''), 'gave no answer'), ((0, '{}', ''), 'did not answer with a list'),
                                (FileNotFoundError('node'), 'node was not found')):
            with self.subTest(message=message):
                self.assert_fails('baseline_present', message, Runner(validate=answer))

    def test_a_dirty_tree_fails(self):
        for dirty in (True, 'false', 0, None):
            with self.subTest(dirty=dirty):
                self.baseline['provenance']['git_dirty'] = dirty
                self.assert_fails('baseline_present', 'git_dirty is not false')

    def test_a_commit_this_repository_does_not_have_fails(self):
        self.assert_fails('baseline_present', 'is not a commit in this repository', Runner(git=(128, '', 'fatal')))
        self.assert_fails('baseline_present', 'git could not look up', Runner(git=FileNotFoundError('git')))
        self.baseline['provenance']['git_commit'] = 'HEAD'
        self.assert_fails('baseline_present', 'is not a full commit id')

    def test_another_origin_fails(self):
        self.baseline['origin'] = 'http://127.0.0.1:8080'
        self.assert_fails('baseline_present', "origin is 'http://127.0.0.1:8080', not https://maps.labouffe.in")


class Malformed(Gate):
    def test_wrong_types_fail_with_a_message(self):
        def row(field, value):
            return lambda: self.ui('u-removed').__setitem__(field, value)
        for name, damage, check, message in (
                ('top', lambda: setattr(self, 'document', []), 'inventory_complete', 'the map has no ui row list'),
                ('text', lambda: setattr(self, 'document', '{'), 'inventory_complete', 'cannot read'),
                ('text guarded', lambda: setattr(self, 'document', '{'), 'acceptance_rows_guarded', 'cannot read'),
                ('row', lambda: self.document['ui'].append(7), 'inventory_complete', 'a ui row is not an object'),
                ('owners', row('owners', 'P01-T001'), 'acceptance_rows_guarded', 'owners is not a list'),
                ('owner', row('owners', [{}]), 'acceptance_rows_guarded', 'owners is not a list'),
                ('quotes', row('reason', {'text': 'x', 'quotes': 3}), 'acceptance_rows_guarded', 'reason.quotes is not a list'),
                ('quote', row('reason', {'text': 'x', 'quotes': [None]}), 'acceptance_rows_guarded', 'a quote is not'),
                ('matches', lambda: self.selector('s-kept').__setitem__('ui', None), 'inventory_complete', 'has no ui list'),
                ('baseline', lambda: setattr(self, 'baseline', []), 'baseline_present', 'not an object'),
                ('baseline text', lambda: setattr(self, 'baseline', 'no'), 'baseline_present', 'JSONDecodeError'),
                ('provenance', lambda: self.baseline.__setitem__('provenance', 'x'), 'baseline_present', 'git_dirty')):
            with self.subTest(name=name):
                self.document, self.baseline = document(), baseline()
                damage()
                self.assert_fails(check, message)


class Command(Gate):
    def test_every_check_runs_after_the_first_fails(self):
        self.document = {}
        self.baseline = None
        code, lines = self.run_gate(Runner(node=(1, '', 'stale')))
        self.assertEqual(code, 1)
        self.assertEqual([(n, s) for n, (s, _) in lines.items()], [(n, 'FAIL') for n in NAMES], self.output)
        self.assertIn('FAIL: phase1, 0 of 4 checks passed', self.output)

    def test_one_failure_is_enough_for_exit_1(self):
        code, lines = self.run_gate(Runner(node=(1, '', 'stale')))
        self.assertEqual(code, 1)
        self.assertEqual([s for s, _ in lines.values()], ['PASS', 'FAIL', 'PASS', 'PASS'], self.output)

    def test_a_crashing_check_is_a_failure_and_the_rest_still_run(self):
        code, lines = self.run_gate(Runner(node=RuntimeError('boom')))
        self.assertEqual(code, 1)
        self.assertEqual(list(lines), NAMES)
        self.assertIn('the check crashed: RuntimeError: boom', lines['inventory_current'][1])

    def test_an_unknown_phase_is_not_implemented(self):
        code, lines = self.run_gate(phase='phase2')
        self.assertEqual((code, lines), (2, {}))
        self.assertIn('phase2 is not implemented', self.output)

    def test_output_is_bounded_however_many_rows_fail(self):
        self.document['ui'] = [{'key': f'k{i}' * 200, **{f'extra{i}': 1}} for i in range(500)]
        self.run_gate()
        self.assertLess(max(map(len, self.output.splitlines())), 4000)
        self.assertIn('more kinds', self.output)


if __name__ == '__main__':
    unittest.main()
