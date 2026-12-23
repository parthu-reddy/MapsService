"""The Liquid Glass phase gate reports each way a phase can be incomplete. Fixtures and a fake runner: no network and no
git history (CP-110). Only the phase 4 tests run node, on their fixture tree, with apps/web's installed parser (the CI
group that runs these installs it). The live documents are checked by the script itself."""
import contextlib
import copy
import importlib.util
import io
import json
import random
import re
import shutil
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
        code, lines = self.run_gate(phase='phase9')
        self.assertEqual((code, lines), (2, {}))
        self.assertIn('phase9 is not implemented', self.output)

    def test_output_is_bounded_however_many_rows_fail(self):
        self.document['ui'] = [{'key': f'k{i}' * 200, **{f'extra{i}': 1}} for i in range(500)]
        self.run_gate()
        self.assertLess(max(map(len, self.output.splitlines())), 4000)
        self.assertIn('more kinds', self.output)


ASSETS = '/assets/' + 'b' * 64
PHASE3_NAMES = ['single_round_trip', 'no_double_download', 'compressed', 'budgets', 'bundle_budget', 'contract_in_place']
REPORT_NAMES = PHASE3_NAMES[:4]


def request(path, start, kind, encoding='br', size=4000, cached=False):
    return {'path': path, 'same_origin': True, 'start_ms': start, 'end_ms': start + 50, 'duration_ms': 50, 'status': 200,
            'failure': None, 'transfer_bytes': 0 if cached else size, 'from_cache': cached, 'content_type': kind,
            'content_encoding': encoding, 'body_bytes': None if cached else size, 'predecessor': None}


def startup_load(phase):
    warm = phase == 'warm'
    return {'first_tile_request_ms': 900 if warm else 2500, 'maplibre_load_ms': 1800 if warm else 4000, 'requests': [
        request('/', 0, 'text/html', size=800),
        request('/assets/index-a1.js', 100, 'text/javascript'),
        request('/api/v1/release/bootstrap', 300, 'application/json'),
        request(ASSETS + '/styles/streets.json', 600, 'application/json', cached=warm),
        request(ASSETS + '/glyphs/0-255.pbf', 700, 'application/x-protobuf', cached=warm),
        request(ASSETS + '/sprites/poi.png', 710, 'image/png', encoding=None, cached=warm),
        request('/fonts/a.woff2', 720, 'font/woff2', encoding=None, cached=warm),
        request('/api/v1/maps-session/session', 800, 'application/json', encoding=None, size=400)]}


def report():
    return {'origin': gate.ORIGIN, 'browsers': {name: {'startup': {p: [startup_load(p)] for p in ('cold', 'warm')}}
                                               for name in gate.BROWSERS}}


def contract():
    shape = {'type': 'object', 'properties': {'version': {}, 'base': {}}}
    answer = {'content': {'application/json': {'schema': {'$ref': '#/components/schemas/ReleaseBootstrap'}}}}
    return {'paths': {gate.BOOTSTRAP_PATH: {'get': {'responses': {'200': answer}}}},
            'components': {'schemas': {'ReleaseBootstrap': shape, 'Other': {'properties': {'id': {}}}}}}


SERVER = 'mux.Handle(base+"v1/", public)\n'
FILES = {
    'apps/web/src/main.tsx': "import {Shell} from './Shell';\nimport type {Area} from './areas/AreaStudio';\n"
                             "import 'react';\nconst studio=()=>import('./areas/AreaStudio');\n",
    'apps/web/src/Shell.tsx': 'export const Shell=1;\n',
    'apps/web/src/shell/Shell.tsx': 'export const Shell=1;\n',
    'apps/web/dist/assets/workspace.js': 'export const w=1;',
    'apps/web/dist/assets/maplibre-gl-worker.mjs': 'export const m=1;',
    'apps/web/dist/index.html': '<script type="module" src="/assets/index.js"></script>'
                                '<link rel="modulepreload" crossorigin href="/assets/workspace.js">'
                                '<link rel="modulepreload" href="/assets/maplibre-gl-worker.mjs?v=6.15.0">',
    'apps/web/src/areas/AreaStudio.tsx': "import {TerraDraw} from 'terra-draw';\nexport const AreaStudio=1;\n",
    'apps/web/dist/assets/index.js': 'console.log(1);',
    'apps/web/dist/assets/shared.js': 'export const a=1;',
    'apps/web/dist/assets/studio.js': 'export const b=1;',
    'internal/releasepool/http.go': 'if path == protocol+"/context" {}\nif parts[1] != "sets" {}\n',
    'internal/nationalrelease/server.go': SERVER, 'internal/regionalmap/regional.go': SERVER,
    'internal/releasestartup/start.go': SERVER,
    'internal/releasebootstrap/bootstrap_test.go': '\n'.join(gate.GO_GUARDS) + '\n',
}


def manifest():
    return {'index.html': {'file': 'assets/index.js', 'src': 'index.html', 'isEntry': True, 'imports': ['_shared.js'],
                           'dynamicImports': ['src/areas/AreaStudio.tsx']},
            '_shared.js': {'file': 'assets/shared.js', 'name': 'shared'},
            'src/shell/Shell.tsx': {'file': 'assets/workspace.js', 'src': 'src/shell/Shell.tsx',
                                      'isDynamicEntry': True, 'imports': ['_shared.js']},
            'src/areas/AreaStudio.tsx': {'file': 'assets/studio.js', 'src': 'src/areas/AreaStudio.tsx',
                                         'isDynamicEntry': True}}


class Phase3(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.report, self.manifest, self.contract = report(), manifest(), contract()
        for name, text in {**FILES, gate.BUDGETS: (ROOT / gate.BUDGETS).read_text()}.items():
            self.write(name, text)

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value))

    def run_gate(self, runner=None, arguments=None):
        for name, value in (('report.json', self.report), ('apps/web/dist/.vite/manifest.json', self.manifest),
                            (gate.CONTRACT, self.contract)):
            if value is not None:
                self.write(name, value)
        if arguments is None:
            arguments = ['--report', str(self.root / 'report.json')]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main(['phase3', *arguments], root=self.root, run=runner or Runner())
        self.output = out.getvalue()
        lines = {m[2]: (m[1], m[3]) for m in re.finditer(r'^(PASS|FAIL) (\w+): (.*)$', self.output, re.M)}
        self.assertEqual(list(lines), PHASE3_NAMES, self.output)
        self.assertNotIn('crashed', self.output)
        return code, lines

    def assert_only_fails(self, message, *checks, **how):
        code, lines = self.run_gate(**how)
        self.assertEqual(code, 1, self.output)
        self.assertEqual([name for name, (state, _) in lines.items() if state == 'FAIL'], list(checks), self.output)
        self.assertIn(message, lines[checks[0]][1])

    def loads(self, phase='cold', browser='chromium-desktop'):
        return self.report['browsers'][browser]['startup'][phase][0]

    def rows(self, phase='cold'):
        return self.loads(phase)['requests']

    def test_a_good_report_and_build_pass_and_print_each_measurement(self):
        code, lines = self.run_gate()
        self.assertEqual((code, [s for s, _ in lines.values()]), (0, ['PASS'] * 6), self.output)
        for line in ('first_tile_request_cold: measured 2.5 s, budget 3.0 s, run chromium-desktop cold 1',
                     'first_tile_request_warm: measured 0.9 s, budget 1.5 s, run webkit-ios-emulated warm 1',
                     'map_load_cold: measured 4 s, budget 5.0 s, run webkit-ios-emulated cold 1',
                     'serial_requests_before_map: measured 1 requests, budget 1 requests, run chromium-desktop warm 1',
                     'asset_bytes_downloaded_twice: measured 0 assets, budget 0, run chromium-desktop warm 1',
                     'initial_js_compressed: measured 0.1 KiB, budget 300 KiB, run dist build',
                     'startup_js_compressed: measured 0.1 KiB, budget 410 KiB, run dist build',
                     'js_file counted (entry): assets/shared.js, 37 bytes gzip',
                     'js_file counted (preloaded): assets/workspace.js, 37 bytes gzip'):
            self.assertIn('  ' + line, self.output)
        self.assertIn('recorded reasons used for .woff2', lines['compressed'][1])
        self.assertEqual(self.output.count('assets/shared.js,'), 1, 'a shared file is counted once')
        self.assertIn('not counted, as in the baseline: assets/maplibre-gl-worker.mjs', self.output)

    def test_the_budgets_are_the_numbers_of_the_plan(self):
        limits, _, problems = gate.load_budgets(ROOT)
        self.assertEqual(problems, [])
        self.assertEqual(limits, {'first_tile_request_cold': 3.0, 'first_tile_request_warm': 1.5, 'map_load_cold': 5.0,
                                  'serial_requests_before_map': 1, 'initial_js_compressed': 300,
                                  'startup_js_compressed': 410,
                                  'asset_bytes_downloaded_twice': 0})

    def test_a_serial_await_before_the_map_fails_single_round_trip(self):
        self.rows().insert(3, request('/api/v1/capabilities', 400, 'application/json', size=600))
        self.assert_only_fails('/api/v1/capabilities, not only release/bootstrap', 'single_round_trip')
        self.assertIn('measured 2 requests, budget 1', self.output)

    def test_an_account_check_that_overlaps_the_bootstrap_is_not_serial(self):
        for phase in ('cold', 'warm'):
            self.rows(phase).insert(3, request('/api/v1/maps-session/session', 349, 'application/json', size=400))
        code, _ = self.run_gate()
        self.assertEqual(code, 0, self.output)
        self.assertIn('serial_requests_before_map: measured 1 requests', self.output)

    def test_an_account_check_after_the_bootstrap_fails_single_round_trip(self):
        # The bootstrap request of these fixtures is answered at 350 ms.
        for start in (350, 500):
            with self.subTest(start=start):
                self.report = report()
                self.rows().insert(3, request('/api/v1/maps-session/session', start, 'application/json', size=400))
                self.assert_only_fails('/api/v1/maps-session/session, not only release/bootstrap', 'single_round_trip')
        self.report = report()
        self.rows()[2]['end_ms'] = None
        self.rows().insert(3, request('/api/v1/maps-session/session', 320, 'application/json', size=400))
        self.assert_only_fails('not only release/bootstrap', 'single_round_trip')

    def test_an_asset_fetched_by_both_paths_fails_no_double_download(self):
        self.rows().append(request(ASSETS + '/styles/streets.json', 900, 'application/json', cached=True))
        self.assert_only_fails('1 assets requested more than once (first: streets.json)', 'no_double_download')

    def test_a_warm_asset_from_the_network_fails_no_double_download(self):
        self.rows('warm')[4].update(from_cache=False, body_bytes=4000)
        self.assert_only_fails('fetched over the network when warm (first: 0-255.pbf)', 'no_double_download')

    def test_an_immutable_web_file_fetched_again_when_warm_fails_no_double_download(self):
        for path in ('/assets/index-BxSUXuYn.js', '/assets/maplibre-gl-worker.mjs'):
            with self.subTest(path=path):
                self.report = report()
                self.rows('warm').append(request(path, 900, 'text/javascript'))
                self.assert_only_fails(f'fetched over the network when warm (first: {path[8:]})', 'no_double_download')
        self.report = report()
        self.rows('warm').append(request('/assets/maplibre-gl-shared.mjs', 900, 'text/javascript'))
        self.assertEqual(self.run_gate()[0], 0, self.output)

    def test_an_unencoded_response_over_1_kib_fails_compressed(self):
        for row in (1, 3, 4):
            with self.subTest(row=row):
                self.report = report()
                self.rows()[row]['content_encoding'] = None
                self.assert_only_fails('bytes without Content-Encoding', 'compressed')
        self.report = report()
        self.rows()[1].update(content_encoding=None, body_bytes=1024)
        self.assertEqual(self.run_gate()[0], 0, self.output)

    def test_a_slow_run_fails_budgets_and_is_named(self):
        for field, value, phase, name in (('first_tile_request_ms', 3001, 'cold', 'first_tile_request_cold'),
                                          ('first_tile_request_ms', 1501, 'warm', 'first_tile_request_warm'),
                                          ('maplibre_load_ms', 5001, 'cold', 'map_load_cold')):
            with self.subTest(name=name):
                self.report = report()
                self.loads(phase, 'webkit-ios-emulated')[field] = value
                self.assert_only_fails(f'{name} is', 'budgets')
                self.assertIn(f'(first: webkit-ios-emulated {phase} 1)', self.output)

    def test_a_static_studio_import_fails_bundle_budget(self):
        self.write('apps/web/src/Shell.tsx', "import {AreaStudio} from './areas/AreaStudio';\n")
        self.assert_only_fails('startup code imports private areas/AreaStudio.tsx statically', 'bundle_budget')
        self.assertIn('startup code imports terra-draw statically', self.output)

    def test_a_preloaded_chunk_that_takes_the_total_over_budget_fails_bundle_budget(self):
        chunk = self.root / 'apps/web/dist/assets/workspace.js'
        chunk.write_bytes(random.Random(1).randbytes(400 * 1024))
        self.assertEqual(self.run_gate()[0], 0, self.output)
        chunk.write_bytes(random.Random(1).randbytes(420 * 1024))
        self.assert_only_fails('startup_js_compressed is', 'bundle_budget')
        self.assertIn('over 410 KiB', self.output)
        self.assertNotIn('initial_js_compressed is', self.output)

    def test_a_studio_import_inside_a_preloaded_chunk_fails_bundle_budget(self):
        self.write('apps/web/src/shell/Shell.tsx', "import {AreaStudio} from '../areas/AreaStudio';\n")
        self.assert_only_fails('startup code imports private areas/AreaStudio.tsx statically', 'bundle_budget')

    def test_a_workspace_that_is_not_preloaded_fails_bundle_budget(self):
        self.write('apps/web/dist/index.html', '<script type="module" src="/assets/index.js"></script>')
        self.assert_only_fails('shell/Shell.tsx is neither imported by the entry nor preloaded', 'bundle_budget')
        self.write('apps/web/dist/index.html', '<link rel="modulepreload" href="/assets/unknown.js">')
        self.assert_only_fails('which the manifest does not describe', 'bundle_budget')

    def test_a_private_static_chunk_or_a_large_entry_fails_bundle_budget(self):
        self.manifest['index.html']['imports'].append('src/areas/AreaStudio.tsx')
        self.assert_only_fails('private chunk src/areas/AreaStudio.tsx is downloaded at startup', 'bundle_budget')
        self.manifest = manifest()
        (self.root / 'apps/web/dist/assets/shared.js').write_bytes(random.Random(1).randbytes(400 * 1024))
        self.assert_only_fails('initial_js_compressed is', 'bundle_budget')
        self.assertNotIn('startup_js_compressed is', self.output)

    def test_web_names_another_build_output(self):
        self.assert_only_fails('no Vite manifest', 'bundle_budget',
                               arguments=['--report', str(self.root / 'report.json'), '--web', str(self.root / 'none')])

    def test_missing_input_of_single_round_trip(self):
        del self.rows()[3]
        self.assert_only_fails('no style fetch in the run', 'single_round_trip')

    def test_missing_input_of_no_double_download(self):
        self.loads('warm')['requests'] = [r for r in self.rows('warm') if not r['path'].startswith(ASSETS + '/g')
                                          and not r['path'].startswith(ASSETS + '/sp')]
        self.rows('warm')[3]['path'] = '/elsewhere/styles/streets.json'
        self.assert_only_fails('no release asset request', 'no_double_download')

    def test_missing_input_of_compressed(self):
        del self.rows()[1]['content_encoding']
        self.assert_only_fails('the report has no size or encoding', 'compressed')

    def test_missing_input_of_budgets(self):
        self.loads()['maplibre_load_ms'] = None
        self.assert_only_fails('map_load_cold was not measured', 'budgets')

    def test_missing_input_of_bundle_budget(self):
        self.manifest = None
        self.assert_only_fails('no Vite manifest', 'bundle_budget')
        self.manifest = {'a': {'file': 'assets/index.js'}}
        self.assert_only_fails('names no entry chunk', 'bundle_budget')
        self.manifest = manifest()
        (self.root / 'apps/web/dist/assets/shared.js').unlink()
        self.assert_only_fails('cannot be read', 'bundle_budget')

    def test_missing_input_of_contract_in_place(self):
        self.contract = None
        self.assert_only_fails('has no /api/v1/release/bootstrap', 'contract_in_place')

    def test_each_contract_defect_fails_contract_in_place(self):
        for message, plant in (
                ('has a v2 path', lambda: self.contract['paths'].__setitem__('/api/v2/release', {})),
                ('second bootstrap path', lambda: self.contract['paths'].__setitem__('/api/v1/bootstrap', {})),
                ('second bootstrap shape', lambda: self.contract['components']['schemas'].__setitem__(
                    'Copy', {'properties': {'version': {}, 'base': {}}})),
                ('v1/context is no longer served', lambda: self.write('internal/releasepool/http.go',
                                                                      'if parts[1] != "sets" {}\n')),
                ('no longer mounts v1/', lambda: self.write('internal/regionalmap/regional.go', '// ' + SERVER)),
                ('the Go guard', lambda: self.write('internal/releasebootstrap/bootstrap_test.go', ''))):
            with self.subTest(message=message):
                self.setUp()
                plant()
                self.assert_only_fails(message, 'contract_in_place')

    def test_an_unusable_report_fails_every_check_that_reads_it(self):
        def missing():
            self.report = None
            (self.root / 'report.json').unlink(missing_ok=True)
        for message, plant, runner in (
                ('cannot read the report', missing, None),
                ('cannot read the report', lambda: setattr(self, 'report', '{'), None),
                ('not https://maps.labouffe.in', lambda: self.report.__setitem__('origin', 'http://localhost:1'), None),
                ('schema errors', lambda: None, Runner(validate=(0, '["bad"]', ''))),
                ('gave no answer', lambda: None, Runner(validate=FileNotFoundError('node'))),
                ('no warm requests', lambda: self.loads('warm').__setitem__('requests', []), None),
                ('no cold requests', lambda: self.report['browsers'].pop('chromium-desktop'), None)):
            with self.subTest(message=message):
                self.report = report()
                plant()
                self.assert_only_fails(message, *REPORT_NAMES, runner=runner)
        self.report = report()
        self.assert_only_fails('--report is required', *REPORT_NAMES, arguments=[])

    def test_a_missing_budget_file_or_metric_fails_the_checks_that_need_it(self):
        budgets = json.loads((ROOT / gate.BUDGETS).read_text())
        budgets['metrics'] = budgets['metrics'][1:]
        self.write(gate.BUDGETS, budgets)
        self.assert_only_fails('no usable first_tile_request_cold', 'single_round_trip', 'no_double_download',
                               'compressed', 'budgets')
        (self.root / gate.BUDGETS).unlink()
        self.assert_only_fails('budgets.json', 'single_round_trip', 'no_double_download', 'compressed', 'budgets',
                               'bundle_budget')


PHASE4_NAMES = ['targets_realised', 'old_layout_gone', 'tokens_only_from_package', 'glass_roles', 'glass_budget',
                'no_rebuild_on_theme', 'frame_floor', 'brand_renamed', 'a11y_clean', 'panels_rehoused', 'no_page_scroll']
PHASE4_TREE = ROOT / 'tests/foundation/fixtures/liquid_glass_phase4'
SRC = 'apps/web/src/'


@unittest.skipUnless((ROOT / 'apps/web/node_modules/vite').is_dir(), 'web packages are not installed')
class Phase4(unittest.TestCase):
    """A small good tree passes all eleven checks; each test spoils a copy of it. The source is really parsed by node
    (apps/web's installed parser); only the report validator is faked."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        shutil.copytree(PHASE4_TREE, self.root, dirs_exist_ok=True)
        for file in gate.STYLESHEETS:
            self.write(f'{gate.PACKAGE}/{file}', (self.root / 'package/theme.css').read_text())
        self.report = report()
        gestures = {'pan': {'ok': True, 'fps': 58.0}}
        self.report['frame_rate'] = {'browser': 'chromium-desktop', 'renderer': 'ANGLE Metal', 'gestures': gestures}
        self.report['provenance'] = {'git_commit': COMMIT, 'git_dirty': False}
        self.write(gate.BOUND_FILES[0], '// the shell spec\n')
        # Unless a test freezes it, the run's report hashes the tree as it is when the gate runs.
        self.frozen, self.git = False, {'diff': (0, '', ''), 'ls-files': (0, '', '')}

    def stamp(self, **changes):
        self.write('browser/report.json', {'status': 'passed', 'inputs_sha256': gate.bound_hashes(self.root), **changes})
        self.frozen = True

    def write(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value))

    def change(self, name, old, new):
        text = (self.root / name).read_text()
        self.assertIn(old, text, name)
        self.write(name, text.replace(old, new, 1))

    def evidence(self, edit, project='chromium-desktop'):
        name = f'browser/phase4-evidence-{project}.json'
        document = json.loads((self.root / name).read_text())
        edit(document)
        self.write(name, document)

    def run_gate(self, arguments=None):
        self.write('report.json', self.report)
        if not self.frozen:
            self.stamp()
            self.frozen = False
        if arguments is None:
            arguments = ['--report', str(self.root / 'report.json'), '--evidence', str(self.root / 'browser')]

        def run(argv, cwd, stdin=None):
            if argv[0] == 'git':
                return subprocess.CompletedProcess(argv, *self.git[argv[1]])
            return Runner()(argv, cwd, stdin) if '-e' in argv else gate.run_command(argv, cwd, stdin)

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = gate.main(['phase4', *arguments], root=self.root, run=run)
        self.output = out.getvalue()
        lines = {m[2]: (m[1], m[3]) for m in re.finditer(r'^(PASS|FAIL) (\w+): (.*)$', self.output, re.M)}
        self.assertEqual(list(lines), PHASE4_NAMES, self.output)
        self.assertNotIn('crashed', self.output)
        return code, lines

    def failing(self, **how):
        return [name for name, (state, _) in self.run_gate(**how)[1].items() if state == 'FAIL']

    def assert_fails(self, check, message, *also):
        failed = self.failing()
        self.assertEqual(sorted(failed), sorted([check, *also]), self.output)
        line = re.search(f'^FAIL {check}: (.*)$', self.output, re.M)[1]
        self.assertIn(message, line)

    def test_the_good_tree_passes_all_eleven_checks(self):
        code, _ = self.run_gate()
        self.assertEqual(code, 0, self.output)
        self.assertIn('PASS: phase4, 11 of 11', self.output)
        self.assertIn('pending, phase 5: Omnibox, 1 names, not checked', self.output)
        self.assertIn('floor 57.0 fps (baseline 60.0)', self.output)

    def test_a_missing_accessible_name_or_component_is_not_realised(self):
        self.change(SRC + 'shell/ControlCluster.tsx', 'label="Fit India"', 'label="India"')
        self.assert_fails('targets_realised', 'ControlCluster has no element named "Fit India"')
        (self.root / SRC / 'shell/ControlCluster.tsx').unlink()
        self.change(SRC + 'shell/Shell.tsx', "import {ControlCluster} from './ControlCluster';\n", '')
        self.assertIn('targets_realised', self.failing())
        self.assertIn('ControlCluster is not built', self.output)

    def test_a_computed_name_counts_by_its_written_part_and_a_name_elsewhere_does_not(self):
        self.change(SRC + 'shell/PlaceCard.tsx', "'Inspect '+name", "'Look at '+name")
        self.assert_fails('targets_realised', 'PlaceCard has no element named "Inspect"')
        self.change(SRC + 'shell/PlaceCard.tsx', "'Look at '+name", "'Inspect '+name")
        self.change(SRC + 'shell/PlaceCard.tsx', '<button>Share</button>', '')
        self.change(SRC + 'shell/WhatsHere.tsx', 'PIN</section>', 'PIN<button>Share</button></section>')
        self.assert_fails('targets_realised', 'PlaceCard has no element named "Share"')

    def test_a_removed_name_that_is_still_written_and_an_unknown_component_fail(self):
        self.change(SRC + 'shell/KeyboardHelp.tsx', 'Drop a pin', 'Map awaiting a published data release')
        self.assert_fails('targets_realised', 'the removed name')
        name = f'{gate.MAP}'
        self.change(name, '"Omnibox"', '"Omnibux"')
        self.assertIn('targets_realised', self.failing())
        self.assertIn('Omnibux belongs to no known phase', self.output)

    def test_an_exception_fails_once_it_no_longer_applies(self):
        self.change(SRC + 'shell/Shell.tsx', '<a href="#panel">', '<a href="#d">Skip to details</a><a href="#panel">')
        self.assert_fails('targets_realised', 'the exception for Shell "Skip to details" no longer applies')
        self.change(SRC + 'shell/Shell.tsx', '<a href="#d">Skip to details</a><a href="#panel">Skip to panel</a>', '')
        self.assert_fails('targets_realised', 'neither "Skip to details" nor its replacement "Skip to panel"')

    def test_the_old_layout_must_be_gone(self):
        for name in ('style.css', 'map/workspace.css', 'map/Workspace.tsx'):
            with self.subTest(name=name):
                self.write(SRC + name, '')
                self.assert_fails('old_layout_gone', f'{name} still exists')
                (self.root / SRC / name).unlink()
        self.change(SRC + 'shell/KeyboardHelp.tsx', 'Drop a pin', 'A good map starts')
        self.assert_fails('old_layout_gone', 'placeholder copy')

    def test_three_grid_columns_fail_however_they_are_written(self):
        sheet = SRC + 'shell/shell.css'
        original = (self.root / sheet).read_text()
        for value in ('grid-template-columns:240px 1fr 320px', 'grid-template-columns:repeat(3,minmax(0,1fr))',
                      'grid-template-columns:[a] 1fr repeat(2,[b] 10px)', 'grid-template:"a b c" 1fr / 1fr 1fr 1fr'):
            with self.subTest(value=value):
                self.write(sheet, original + '.x{%s}' % value)
                self.assert_fails('old_layout_gone', 'three or more columns')
        self.write(sheet, original + '.x{grid-template-columns:minmax(1px,2px) 1fr;grid-template-rows:1fr 1fr 1fr}')
        self.assertEqual(self.failing(), [], self.output)

    def test_each_kind_of_own_value_fails_tokens(self):
        sheet = SRC + 'shell/shell.css'
        original = (self.root / sheet).read_text()
        for css, message in (('color:#fff', 'literal colour'), ('background:white', 'literal colour'),
                             ('border:1px solid rgba(0,0,0,.2)', 'literal colour'), ('--mine:hsl(0 0% 0%)', 'literal colour'),
                             ('box-shadow:0 0 4px var(--color-ink)', 'literal box-shadow'),
                             ('backdrop-filter:blur(4px)', 'literal backdrop-filter'),
                             ('border-top-left-radius:8px', 'literal border-radius'),
                             ('transition:opacity .2s', 'literal duration'),
                             ('animation-duration:300ms', 'literal duration'),
                             ('color:var(--color-mine)', '--color-mine is not a package token')):
            with self.subTest(css=css):
                self.write(sheet, original + '.x{%s}' % css)
                failed = self.failing()
                self.assertIn('tokens_only_from_package', failed, self.output)
                self.assertIn(message, self.output)
        self.write(sheet, original + '.x{content:"#fff red";background:url("#a") var(--color-paper);white-space:nowrap;'
                                     'border-radius:var(--radius-full) 0;transition:none 0s}')
        self.assertEqual(self.failing(), [], self.output)

    def test_no_stylesheet_is_excused_and_the_pulse_exception_fails_once_its_rule_is_gone(self):
        for name in ('areas/studio.css', 'roads/roads.css', 'country.css'):
            with self.subTest(name=name):
                original = (self.root / SRC / name).read_text()
                self.write(SRC + name, '.x{color:#000}')
                self.assert_fails('tokens_only_from_package', f'literal colour (first: {SRC}{name}')
                self.write(SRC + name, original)
        self.change(SRC + 'shell/shell.css', 'location-pulse 2s', 'location-pulse var(--duration-fast)')
        self.assert_fails('tokens_only_from_package', 'location-pulse 2s var(--ease-out) infinite no longer applies')

    def test_glass_outside_the_floating_parts_fails_however_it_is_made(self):
        card = SRC + 'shell/PlaceCard.tsx'
        original = (self.root / card).read_text()
        for element in ('<Surface variant="glass-float" className="map-toast"/>', '<IconButton label="x">x</IconButton>',
                        "<div data-surface={name?'glass-overlay':undefined}/>",
                        "<div style={surfaceStyle({variant:'glass-chrome'})}/>", '<Surface variant={name}/>'):
            with self.subTest(element=element):
                self.write(card, original.replace('<button>Share</button>', '<button>Share</button>' + element))
                self.assert_fails('glass_roles', 'glass' if 'variant={name}' not in element else 'not written out')
        self.write(card, original.replace('<button>Share</button>', '<button>Share</button><Surface/><Surface variant="solid"/>'))
        self.assertEqual(self.failing(), [], self.output)
        self.write(card, original)
        self.change(SRC + 'shell/shell.css', 'backdrop-filter:none', 'backdrop-filter:var(--color-ink)')
        self.assert_fails('glass_roles', 'Maps CSS makes its own glass')

    def test_a_fifth_glass_surface_or_none_counted_fails_the_budget(self):
        for glass, message in ((5, 'over 4'), (0, 'nothing was measured'), (None, 'nothing was measured')):
            with self.subTest(glass=glass):
                self.evidence(lambda d: d['states'][3].update(glass=glass))
                self.assert_fails('glass_budget', message)

    def test_theme_in_the_construction_dependencies_fails(self):
        self.change(SRC + 'map/useMapInstance.ts', '[container,scope]', '[container,scope,theme]')
        self.assert_fails('no_rebuild_on_theme', 'theme is a dependency')

    def test_a_second_context_or_no_record_of_the_switch_fails(self):
        for edit, message in ((lambda d: d['theme_switch'].update(contexts_after=2), 'from 1 to 2'),
                              (lambda d: d['theme_switch'].update(contexts_before=0, contexts_after=0), 'counts no'),
                              (lambda d: d.pop('theme_switch'), 'no theme_switch record')):
            with self.subTest(message=message):
                shutil.copytree(PHASE4_TREE / 'browser', self.root / 'browser', dirs_exist_ok=True)
                self.evidence(edit)
                self.assert_fails('no_rebuild_on_theme', message)

    def test_the_pan_must_keep_the_floor(self):
        pan = self.report['frame_rate']['gestures']['pan']
        pan['fps'] = 56.9
        self.assert_fails('frame_floor', 'under 57.0')
        pan['fps'] = 57.0
        self.assertEqual(self.failing(), [], self.output)
        self.write(gate.BASELINE, {'frame_rate': {'browser': 'chromium-desktop', 'renderer': 'ANGLE Metal',
                                                  'gestures': {'pan': {'ok': True, 'fps': 50}}}})
        pan['fps'] = 54.0
        self.assert_fails('frame_floor', 'under 55.0')
        pan.update(fps=60, ok=False)
        self.assert_fails('frame_floor', 'no hardware')
        pan.update(ok=True)
        self.report['frame_rate']['renderer'] = 'SwiftShader'
        self.assert_fails('frame_floor', 'no hardware')

    def test_missing_evidence_is_a_failure_that_names_the_file(self):
        code, lines = self.run_gate(arguments=[])
        self.assertEqual(code, 1)
        for check in ('glass_budget', 'no_rebuild_on_theme', 'a11y_clean', 'no_page_scroll'):
            self.assertEqual(lines[check][0], 'FAIL', self.output)
            self.assertIn('phase4-evidence*.json', lines[check][1])
        self.assertIn('--report', lines['frame_floor'][1])
        (self.root / 'browser/phase4-evidence-webkit-ios-emulated.json').unlink()
        self.assertEqual(self.failing(), ['glass_budget', 'no_rebuild_on_theme', 'a11y_clean', 'no_page_scroll'])
        self.assertIn('webkit-ios-emulated home light', self.output)

    def test_a_state_recorded_twice_or_a_malformed_file_fails(self):
        self.write('browser/retry/phase4-evidence-again.json', (self.root / 'browser/phase4-evidence-chromium-desktop.json').read_text())
        self.assertIn('a state is recorded twice', self.failing() and self.output)
        self.write('browser/retry/phase4-evidence-again.json', '{')
        self.assertIn('glass_budget', self.failing())
        self.assertIn('phase4-evidence-again.json', self.output)

    EVIDENCE_CHECKS = ['glass_budget', 'no_rebuild_on_theme', 'a11y_clean', 'no_page_scroll']

    def assert_evidence_refused(self, message):
        self.assertEqual(self.failing(), self.EVIDENCE_CHECKS, self.output)
        for check in self.EVIDENCE_CHECKS:
            self.assertIn(message, re.search(f'^FAIL {check}: (.*)$', self.output, re.M)[1])

    def test_a_source_file_or_spec_changed_since_the_run_is_stale_evidence(self):
        for name in (SRC + 'shell/shell.css', gate.BOUND_FILES[0]):
            with self.subTest(name=name):
                original = (self.root / name).read_text()
                self.stamp()
                self.write(name, original + '/* later */\n')
                self.assert_evidence_refused(f'changed since the run: {name}')
                self.write(name, original)

    def test_a_file_the_run_never_saw_or_one_since_removed_is_named_at_most_three(self):
        self.stamp()
        for number in range(5):
            self.write(f'{SRC}new{number}.css', '')
        self.assert_evidence_refused(f'not among the run\'s inputs: {SRC}new0.css, {SRC}new1.css, {SRC}new2.css and 2 more')
        self.stamp()
        for number in range(5):
            (self.root / f'{SRC}new{number}.css').unlink()
        self.assert_evidence_refused(f'were in the run and are gone: {SRC}new0.css')
        self.frozen = False
        self.write(SRC + '.DS_Store', 'x')
        self.assertEqual(self.failing(), [], self.output)

    def test_a_run_that_did_not_pass_or_has_no_report_is_no_evidence(self):
        for changes, message in (({'status': 'failed'}, 'its status is failed'), ({'status': 'ran'}, 'its status is ran'),
                                 ({'inputs_sha256': None}, 'no inputs_sha256')):
            with self.subTest(changes=changes):
                self.stamp(**changes)
                self.assert_evidence_refused(message)
        (self.root / 'browser/report.json').unlink()
        self.assert_evidence_refused('not a map run directory with a report.json')

    def test_the_frame_report_must_be_from_a_clean_tree_of_this_web_source(self):
        self.run_gate()
        self.assertIn(f'frame report: recorded from commit {COMMIT[:12]}', self.output)
        for git, message in (({'diff': (1, '', ''), 'ls-files': (0, '', '')}, 'is not what it was'),
                             ({'diff': (0, '', ''), 'ls-files': (0, 'apps/web/src/new.ts', '')}, 'is not what it was')):
            with self.subTest(git=git):
                self.git = git
                self.assert_fails('frame_floor', message)
        self.git = {'diff': (0, '', ''), 'ls-files': (0, '', '')}
        self.report['provenance']['git_dirty'] = True
        self.assert_fails('frame_floor', 'uncommitted changes')
        del self.report['provenance']
        self.assert_fails('frame_floor', 'names no commit')

    def test_atlas_in_a_page_or_in_text_fails(self):
        self.change('apps/web/index.html', '<title>labouffe Maps', '<title>Atlas · Maps')
        self.assert_fails('brand_renamed', 'not "labouffe Maps"')
        self.change('apps/web/index.html', '<title>Atlas · Maps', '<title>labouffe Maps')
        for old, new in (('>labouffe Maps</a>', '>atlas</a>'), ('<div className="shell">', '<div className="shell" title="Atlas">'),
                         ('>ready</span>', ">{'Atlas ready'}</span>")):
            with self.subTest(new=new):
                original = (self.root / SRC / 'shell/Shell.tsx').read_text()
                self.change(SRC + 'shell/Shell.tsx', old, new)
                self.assert_fails('brand_renamed', 'still says "Atlas"')
                self.write(SRC + 'shell/Shell.tsx', original)

    def test_a_serious_violation_or_no_axe_run_fails(self):
        for edit, message in ((lambda s: s['axe']['violations'].append({'rule': 'button-name', 'impact': 'serious'}),
                               'serious axe violation button-name'),
                              (lambda s: s['axe']['violations'].append({'rule': 'aria', 'impact': 'critical'}), 'critical'),
                              (lambda s: s.pop('axe'), 'axe-core was not run')):
            with self.subTest(message=message):
                shutil.copytree(PHASE4_TREE / 'browser', self.root / 'browser', dirs_exist_ok=True)
                self.evidence(lambda d: edit(d['states'][0]))
                self.assert_fails('a11y_clean', message)

    def test_a_removed_panel_is_not_rehoused(self):
        self.change(SRC + 'shell/Levels.tsx', '<SavedRoutePanel/>', '')
        self.assert_fails('panels_rehoused', 'SavedRoutePanel is not mounted in the directions level')
        self.change(SRC + 'shell/Levels.tsx', '<Sheet label="Map panel">', '<div>')
        self.change(SRC + 'shell/Levels.tsx', '</Sheet>', '</div>')
        self.assertIn('panels_rehoused', self.failing())
        self.assertIn('renders no Sheet', self.output)

    def test_ten_pixels_of_overflow_either_way_fail(self):
        for side, size, value in (('width', 'inner_width', 400), ('height', 'inner_height', 854)):
            with self.subTest(side=side):
                shutil.copytree(PHASE4_TREE / 'browser', self.root / 'browser', dirs_exist_ok=True)
                self.evidence(lambda d: d['states'][5]['scroll'].update({f'scroll_{side}': value}),
                              'webkit-ios-emulated')
                self.assert_fails('no_page_scroll', f'the page scrolls 10 px in {side}')


if __name__ == '__main__':
    unittest.main()
