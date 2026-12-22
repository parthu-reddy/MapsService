"""Hosted CI summaries may expose static test symbols, never raw failure values."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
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
            rows={'test_stack_rollout.UpScript.test_overlapping_rollouts_are_refused':'ok',
                  'test_stack_rollout.UpScript.test_lock':'skipped','test_a.B.test_c':'failed',
                  private:'failed','test_a.B.test_d':private,'test_a.B.test_e':42,'plain':'ok'}
            path.write_text(json.dumps({'tests':{test:{'outcome':outcome,'seconds':1} for test,outcome in rows.items()},'fixtures':{}}))
            actual=ci.safe_unittest_outcomes(path)
            self.assertEqual(actual,{'test_a.B.test_c':'failed','test_stack_rollout.UpScript.test_lock':'skipped',
                                     'test_stack_rollout.UpScript.test_overlapping_rollouts_are_refused':'ok'})
            self.assertNotIn('PRIVATE',json.dumps(actual))
            for text in ('[]','not json','{"tests":[]}','{}'):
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

ROOT=Path(__file__).resolve().parents[2]

def run_outcomes(folder,source):
    """unittest_outcomes.py over one temporary test module; returns (exit code, the outcomes file)."""
    (folder/'test_sample.py').write_text(source)
    destination=folder/'foundation-outcomes.json'
    code=subprocess.run([sys.executable,str(ROOT/'scripts/dev/unittest_outcomes.py'),str(folder),str(destination)],capture_output=True,timeout=60).returncode
    return code,destination

class PythonTimesTest(unittest.TestCase):
    def test_a_slow_test_and_its_class_fixtures_have_their_seconds_even_when_the_suite_fails(self):
        source="""import time,unittest
class Slow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):time.sleep(0.3)
    @classmethod
    def tearDownClass(cls):time.sleep(0.2)
    def setUp(self):time.sleep(0.1)
    def tearDown(self):time.sleep(0.1)
    def test_slow(self):time.sleep(0.2)
    def test_fails(self):self.fail('PRIVATE value')
class Quick(unittest.TestCase):
    def test_quick(self):pass
"""
        with tempfile.TemporaryDirectory() as folder:
            code,path=run_outcomes(Path(folder),source)
            self.assertEqual(code,1)
            line=ci.times_line('foundation',Path(folder),ROOT)
        record=json.loads(line)
        self.assertNotIn('PRIVATE',line)
        self.assertNotIn('exit_code',record)
        self.assertGreaterEqual(record['test_seconds']['test_sample.Slow.test_slow'],0.39)
        self.assertGreaterEqual(record['test_seconds']['test_sample.Slow.test_fails'],0.19)
        self.assertLess(record['test_seconds']['test_sample.Quick.test_quick'],0.19)
        self.assertGreaterEqual(record['fixture_seconds']['test_sample.Slow'],0.49)
        self.assertNotIn('test_sample.Quick',record['fixture_seconds'])

    def test_module_fixtures_are_counted(self):
        source="""import time,unittest
def setUpModule():time.sleep(0.2)
def tearDownModule():time.sleep(0.2)
class Only(unittest.TestCase):
    def test_quick(self):pass
"""
        with tempfile.TemporaryDirectory() as folder:
            code,path=run_outcomes(Path(folder),source)
            self.assertEqual(code,0)
            self.assertGreaterEqual(ci.python_times(path)['fixture_seconds']['test_sample.Only'],0.39)

    def test_private_keys_and_values_that_are_not_seconds_never_leave_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'deploy-outcomes.json'
            path.write_text(json.dumps({'tests':{'PRIVATE value':{'seconds':1},'t.C.test_text':{'seconds':'PRIVATE'},
                't.C.test_bool':{'seconds':True},'t.C.test_negative':{'seconds':-1},'t.C.test_nan':{'seconds':float('nan')},
                't.C.test_ok':{'seconds':1.23456,'outcome':'PRIVATE'},'t.C.test_bare':'PRIVATE'},'fixtures':{'PRIVATE x':2,'t.C':'PRIVATE'}}))
            self.assertEqual(json.loads(ci.times_line('deploy',Path(folder),ROOT)),
                             {'operation':'foundation_ci','stage':'deploy','test_seconds':{'t.C.test_ok':1.235},'fixture_seconds':{}})
            for text in ('not json','[]','{"tests":1}','{"tests":{}}',''):
                path.write_text(text)
                self.assertIsNone(ci.times_line('deploy',Path(folder),ROOT),text)
            self.assertIsNone(ci.times_line('performance',Path(folder),ROOT))

class NodeTimesTest(unittest.TestCase):
    def test_the_hosted_line_has_places_and_seconds_and_never_a_title(self):
        private='PRIVATE-caller-value'
        source="""import {test} from 'node:test';
await new Promise(resolve=>setTimeout(resolve,300));
test('%(p)s slow',async t=>{await t.test('%(p)s subtest',()=>new Promise(resolve=>setTimeout(resolve,200)));});
for(const n of [1,2])test('%(p)s same title',()=>{});
test('%(p)s fails',()=>{throw Error('%(p)s')});
"""%{'p':private}
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();(root/'tests/performance').mkdir(parents=True);(root/'scripts/dev').mkdir(parents=True)
            shutil.copy(ROOT/'scripts/dev/node_times_reporter.mjs',root/'scripts/dev')
            (root/'tests/performance/sample.test.mjs').write_text(source)
            argv=ci.timed_node(root,'performance-node','--test','tests/performance/sample.test.mjs')
            done=subprocess.run(argv,cwd=root,capture_output=True,text=True,timeout=60)
            line=ci.times_line('performance-node',root,root)
            self.assertEqual(done.returncode,1,done.stderr)
            # The failure layout safe_node_failures reads is still what node prints.
            self.assertIn('\ntest at tests/performance/sample.test.mjs:5:1\n',done.stdout)
        record=json.loads(line)
        self.assertNotIn('PRIVATE',line)
        self.assertNotIn('exit_code',record)
        self.assertEqual(sorted(row[:2] for row in record['test_seconds']),[['tests/performance/sample.test.mjs',n] for n in (3,3,4,4,5)])
        self.assertGreaterEqual(max(row[2] for row in record['test_seconds']),0.19)
        # The file's seconds include loading it, which no test's do.
        self.assertGreaterEqual(record['file_seconds']['tests/performance/sample.test.mjs'],0.49)

    def test_a_malformed_or_foreign_timing_file_gives_no_line(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'map-contracts-times.jsonl'
            self.assertIsNone(ci.times_line('map-contracts',Path(folder),ROOT))
            real=str(ROOT/'tests/map/model.test.mjs')
            bad=['PRIVATE','[]','7','{"file":1,"line":1,"seconds":1}',json.dumps({'file':real,'line':'PRIVATE','seconds':1}),
                 json.dumps({'file':real,'line':1,'seconds':'PRIVATE'}),json.dumps({'file':str(ROOT/'tests/map/PRIVATE.test.mjs'),'line':1,'seconds':1}),
                 json.dumps({'file':str(ROOT/'scripts/dev/ci.py'),'line':1,'seconds':1}),json.dumps({'file':'/PRIVATE/x.test.mjs','seconds':1})]
            path.write_text('\n'.join(bad))
            self.assertIsNone(ci.times_line('map-contracts',Path(folder),ROOT))
            path.write_bytes(b'\xff\xfe')
            self.assertIsNone(ci.times_line('map-contracts',Path(folder),ROOT))
            # A stage cut off by its budget keeps the finished tests.
            path.write_text(json.dumps({'file':real,'line':3,'seconds':2,'name':'PRIVATE'})+'\n{"file":')
            self.assertEqual(json.loads(ci.times_line('map-contracts',Path(folder),ROOT))['test_seconds'],[['tests/map/model.test.mjs',3,2.0]])
            self.assertNotIn('PRIVATE',ci.times_line('map-contracts',Path(folder),ROOT))

class MainPrintsTimesTest(unittest.TestCase):
    def test_every_suite_prints_its_times_when_every_stage_fails_and_stage_lines_still_parse(self):
        sys.path.insert(0,str(ROOT/'scripts/deploy'))
        import pipeline_report
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve()
            for name in ('apps/web/src/api-schema.d.ts','tests/map/a.test.mjs','tests/performance/b.test.mjs','scripts/testing/browser_scopes.mjs'):
                (root/name).parent.mkdir(parents=True,exist_ok=True);(root/name).write_text('')
            def owned(argv,**_):
                if 'scripts/dev/unittest_outcomes.py' in argv:
                    Path(argv[-1]).write_text(json.dumps({'tests':{'t.C.test_x':{'outcome':'failed','seconds':2}},'fixtures':{}}))
                for option in argv:
                    if option.startswith('--test-reporter-destination=') and option.endswith('.jsonl'):
                        file=next(a for a in argv if a.endswith(('.test.mjs','browser_scopes.mjs')))
                        Path(option.split('=',1)[1]).write_text(json.dumps({'file':str(root/file),'line':1,'seconds':3}))
                return subprocess.CompletedProcess(argv,1,'','')
            printed=io.StringIO()
            with mock.patch.multiple(ci,ROOT=root,__file__=str(root/'scripts/dev/ci.py'),owned_run=owned,sha=lambda p:'x',install_cancellation=lambda:None),redirect_stdout(printed):
                self.assertTrue(ci.main())
        lines=printed.getvalue().splitlines()
        timed=[json.loads(line)['stage'] for line in lines if '"test_seconds"' in line]
        self.assertEqual(timed,[stage for stage in ci.STAGES if stage in ci.UNITTEST_STAGES+ci.TIMED_NODE_STAGES])
        seconds,failed=pipeline_report.ci_stages('\n'.join('2026-12-22T00:00:00Z '+line for line in lines),'2026-12-22T00:00:00Z')
        self.assertEqual(list(seconds),list(ci.STAGES));self.assertEqual(failed,list(ci.STAGES))

if __name__=='__main__':unittest.main()
