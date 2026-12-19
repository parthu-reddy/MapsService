"""Hosted CI summaries may expose static test symbols, never raw failure values."""
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
import ci

class HostedDiagnosticsTest(unittest.TestCase):
    def test_go_failure_discards_private_subtest_and_output_values(self):
        private='PRIVATE-caller-value'
        records=[{'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':'TestJavaProducerContract/'+private,'Output':private},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity'},
                 {'Action':'fail','Package':private,'Test':'TestJavaProducerContract'},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':private},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':42}]
        actual=ci.safe_go_failures('\n'.join([json.dumps(row) for row in records]+['malformed', '[]']))
        self.assertEqual(actual,[{'package':'mapsservice.local/maps/internal/identity','test':''},
                                 {'package':'mapsservice.local/maps/internal/identity','test':'TestJavaProducerContract'}])
        self.assertNotIn(private,json.dumps(actual))

    def test_unittest_outcomes_keep_only_test_ids_and_known_outcomes(self):
        import tempfile
        private='PRIVATE value; with spaces'
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'outcomes.json'
            path.write_text(json.dumps({'test_stack_rollout.UpScript.test_overlapping_rollouts_are_refused':'ok',
                                        'test_stack_rollout.UpScript.test_lock':'skipped','test_a.B.test_c':'failed',
                                        private:'failed','test_a.B.test_d':private,'test_a.B.test_e':42,'plain':'ok'}))
            actual=ci.safe_unittest_outcomes(path)
            self.assertEqual(actual,{'test_a.B.test_c':'failed','test_stack_rollout.UpScript.test_lock':'skipped',
                                     'test_stack_rollout.UpScript.test_overlapping_rollouts_are_refused':'ok'})
            self.assertNotIn('PRIVATE',json.dumps(actual))
            for text in ('[]','not json'):
                path.write_text(text);self.assertEqual(ci.safe_unittest_outcomes(path),{})
            self.assertEqual(ci.safe_unittest_outcomes(Path(folder)/'missing.json'),{})

    def test_node_failures_give_places_and_never_names_or_values(self):
        # The layout node 24 --test printed for a forced failure on 18 Dec 2026.
        private='PRIVATE value'
        output=('✖ failing tests:\n\ntest at tests/performance/p14-load.test.mjs:156:1\n✖ '+private+' (14116.4ms)\n  AssertionError: '+private+
                '\n  17 !== 15\n      at TestContext.<anonymous> (file:///home/x/tests/performance/p14-load.test.mjs:166:9)\n\n'
                'test at tests/performance/absent.test.mjs:1:1\n✖ x\n\ntest at '+private+':2:1\n✖ x\n\ntest at tests/performance/load.test.mjs:9:1\n✖ x\n')
        actual=ci.safe_node_failures(output)
        self.assertEqual(actual,[{'package':'tests/performance/p14-load.test.mjs','test':'line 156','failed_at':'line 166'},
                                 {'package':'tests/performance/load.test.mjs','test':'line 9','failed_at':''}])
        self.assertNotIn('PRIVATE',json.dumps(actual))
        self.assertEqual(ci.safe_node_failures(''),[])
        self.assertTrue(set(ci.NODE_STAGES)<=set(ci.STAGES))

    def test_public_summary_never_serializes_private_command_or_raw_logs(self):
        private='PRIVATE-driver-argument'
        row={'argv':[private],'stdout':private,'stderr':private,'exit_code':1,'timed_out':False,'timeout_seconds':120,'elapsed_seconds':.1}
        actual=ci.public_summary([row],['GATE_FAILED'],True)
        self.assertFalse(actual['passed']);self.assertTrue(actual['complete'])
        self.assertEqual(actual['commands'][0]['stage'],'go-version')
        self.assertNotIn(private,json.dumps(actual))

class GoWorkersTest(unittest.TestCase):
    def test_github_runner_uses_every_core_and_a_developer_machine_keeps_two(self):
        # foundation-checks run 49204273924 spent about 360 s in Go with two workers on a four-core runner.
        self.assertEqual(ci.go_workers({'GITHUB_ACTIONS':'true'},4),'4')
        self.assertEqual(ci.go_workers({'GITHUB_ACTIONS':'true'},None),'2')
        self.assertEqual(ci.go_workers({},12),'2')
        self.assertEqual(ci.go_workers({'GITHUB_ACTIONS':'false'},12),'2')
        source=(Path(__file__).resolve().parents[2]/'scripts/dev/ci.py').read_text()
        self.assertIn("GOMAXPROCS=cores,",source)
        self.assertIn("GOFLAGS='-mod=readonly -p='+cores,",source)

class UnittestStagesTest(unittest.TestCase):
    def test_every_python_suite_records_its_test_outcomes_for_the_hosted_log(self):
        # foundation-checks run 49230866846 failed foundation and performance without naming a test.
        source=(Path(__file__).resolve().parents[2]/'scripts/dev/ci.py').read_text()
        self.assertEqual(ci.UNITTEST_STAGES,('foundation','maintenance','deploy','performance'))
        for stage in ci.UNITTEST_STAGES:
            self.assertIn(stage,ci.STAGES)
            self.assertIn(f"['python3','scripts/dev/unittest_outcomes.py','tests/{stage}',str(run/'{stage}-outcomes.json')]",source)
        self.assertNotIn("'unittest','discover'",source)
