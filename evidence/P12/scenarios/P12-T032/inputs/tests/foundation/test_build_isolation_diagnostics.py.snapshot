"""Controller failures retain evidence before resource diagnostics and refusal."""
import ast
import copy
import json
from pathlib import Path
import secrets
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[2]

class BuildIsolationDiagnostics(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name)
        self.report = {'commands': []}
        self.events = []
        self.exit_code = 0
        tree = ast.parse((ROOT/'scripts/releasecomposition/build_isolation.py').read_text())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
        function = next(n for n in main.body if isinstance(n, ast.FunctionDef) and n.name == 'call')
        import time
        scope = dict(time=time, out=self.out, stamp='owned-run', ROOT=ROOT, env={}, report=self.report,
                     stage_event=lambda *a, **k: self.events.append(k),
                     run=lambda *a, **k: SimpleNamespace(returncode=self.exit_code, stdout='retained result', stderr='safe failure'))
        exec(compile(ast.Module(body=[function], type_ignores=[]), '<actual-controller-call>', 'exec'), scope)
        self.call = scope['call']
        self.main = main

    def test_builder_placement_matches_pinned_policy_and_refuses_serving_core(self):
        # Execute the actual command builder and post-inspection guards. No
        # containers are launched and no candidate work is substituted.
        policy = json.loads((ROOT/'evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json').read_text())
        candidate_cpu = policy['cpu_placement']['candidate']
        self.assertEqual(candidate_cpu, '5')
        scope = dict(secrets=secrets, owned=[], rated=True, label='owned-label', stamp='owned-run',
                     runtime=self.out, prepared=self.out/'prepared', out=self.out, proof=self.out/'proof',
                     jobs=self.out/'jobs', RELEASE='owned-release', image='owned-image',
                     POLICY={'builder_memory_bytes': 768 << 20})
        worker = next(n for n in self.main.body if isinstance(n, ast.FunctionDef) and n.name == 'worker')
        guards = [n for n in ast.walk(self.main) if isinstance(n, ast.If) and
                  any(isinstance(c, ast.Constant) and c.value in
                      ['builder_isolation_not_applied', 'builder_cpu_placement_mismatch']
                      for statement in n.body for c in ast.walk(statement)) and
                  all(isinstance(statement, ast.Raise) for statement in n.body)]
        self.assertEqual(len(guards), 2)
        exec(compile(ast.Module(body=[worker], type_ignores=[]), '<actual-builder-command>', 'exec'), scope)
        for stage, exhausted in [('healthy', False), ('exhausted', True)]:
            _, command = scope['worker'](stage, exhausted)
            self.assertEqual(command[command.index('--cpuset-cpus')+1], candidate_cpu)
        guard = compile(ast.Module(body=guards, type_ignores=[]), '<actual-builder-inspection>', 'exec')
        valid = {'Config': {'Labels': {'owned-label': 'owned-run'}},
                 'HostConfig': {'Memory': 768 << 20, 'NanoCpus': 1_000_000_000, 'CpusetCpus': candidate_cpu}}
        scope['config'] = valid
        exec(guard, scope)
        for cpu in ['3', '4', '6', '']:
            with self.subTest(cpu=cpu):
                scope['config'] = copy.deepcopy(valid)
                scope['config']['HostConfig']['CpusetCpus'] = cpu
                with self.assertRaisesRegex(ValueError, '^builder_cpu_placement_mismatch$'):
                    exec(guard, scope)
        for field, value in [('Memory', 1), ('NanoCpus', 2_000_000_000)]:
            with self.subTest(field=field):
                scope['config'] = copy.deepcopy(valid)
                scope['config']['HostConfig'][field] = value
                with self.assertRaisesRegex(ValueError, '^builder_isolation_not_applied$'):
                    exec(guard, scope)

    def test_failed_load_returns_code_after_retaining_first_failure(self):
        self.exit_code = 1
        result = self.call('baseline-load', ['owned-load'], required=False)
        self.assertEqual(result, ('retained result', 1))
        self.assertEqual((self.out/'baseline-load.stdout').read_text(), 'retained result')
        self.assertEqual((self.out/'baseline-load.stderr').read_text(), 'safe failure')
        self.assertEqual(self.report['commands'][0]['exit_code'], 1)
        self.assertEqual(self.events[-1]['error_kind'], 'command_failed')

    def test_required_failure_still_refuses_after_retention(self):
        self.exit_code = 1
        with self.assertRaisesRegex(ValueError, '^owned_command_failed:native-build$'):
            self.call('native-build', ['owned-builder'])
        self.assertTrue((self.out/'native-build.stderr').exists())
        self.assertEqual(self.report['commands'][0]['exit_code'], 1)

    def test_success_keeps_existing_plain_stdout_contract(self):
        self.assertEqual(self.call('native-build', ['owned-builder']), 'retained result')
        self.assertEqual(self.events[-1]['error_kind'], 'none')

if __name__ == '__main__':
    unittest.main()
