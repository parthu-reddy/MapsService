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
        package,name='mapsservice.local/maps/internal/identity',next((ci.ROOT/'internal/identity').glob('*_test.go')).name
        # A subtest that passed prints a place too, and the last line of the failed one is the assertion that ended it.
        records=[{'Action':'output','Package':package,'Test':'TestJavaProducerContract'+subtest,'Output':text+'\n'}
                 for subtest,text in (('/passed',f'    {name}:5: {private}'),('/'+private,private),('/'+private,f'        {name}:12: {private}'),
                                      ('/'+private,f'        {name}:41: {private}'),('/'+private,'    nosuch_test.go:7: '+private))]
        records+=[{'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':'TestJavaProducerContract/'+private,'Output':private},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity'},
                 {'Action':'fail','Package':private,'Test':'TestJavaProducerContract'},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':private},
                 {'Action':'fail','Package':'mapsservice.local/maps/internal/identity','Test':42}]
        actual=ci.safe_go_failures('\n'.join([json.dumps(row) for row in records]+['malformed', '[]']))
        self.assertEqual(actual,[{'package':'mapsservice.local/maps/internal/identity','test':'','failed_at':''},
                                 {'package':'mapsservice.local/maps/internal/identity','test':'TestJavaProducerContract','failed_at':name+':41'}])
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
        output=('✖ failing tests:\n\ntest at tests/performance/p14-t005.test.mjs:156:1\n✖ '+private+' (14116.4ms)\n  AssertionError: '+private+
                '\n  17 !== 15\n      at TestContext.<anonymous> (file:///home/x/tests/performance/p14-t005.test.mjs:166:9)\n\n'
                'test at tests/performance/absent.test.mjs:1:1\n✖ x\n\ntest at '+private+':2:1\n✖ x\n\ntest at tests/performance/load.test.mjs:9:1\n✖ x\n')
        actual=ci.safe_node_failures(output)
        self.assertEqual(actual,[{'package':'tests/performance/p14-t005.test.mjs','test':'line 156','failed_at':'line 166'},
                                 {'package':'tests/performance/load.test.mjs','test':'line 9','failed_at':''}])
        self.assertNotIn('PRIVATE',json.dumps(actual))
        self.assertEqual(ci.safe_node_failures(''),[])
        self.assertTrue(set(ci.NODE_STAGES)<=set(ci.STAGES))

    def test_a_broken_design_budget_names_what_broke_it_and_nothing_else(self):
        # publish-images run 52392616718 said only that design-budget failed.
        output='Worse than config/design-budget.json:\n  python_copies: a.py one, b.py two have the same body: move it\nPRIVATE line\n  PRIVATE: x\n'
        self.assertEqual(ci.budget_findings(output),['python_copies: a.py one, b.py two have the same body: move it'])
        self.assertIn("'findings':budget_findings(out)",(Path(__file__).resolve().parents[2]/'scripts/dev/ci.py').read_text())

    def test_public_summary_never_serializes_private_command_or_raw_logs(self):
        private='PRIVATE-driver-argument'
        row={'stage':'go-vet','argv':[private],'stdout':private,'stderr':private,'exit_code':1,'timed_out':False,'timeout_seconds':120,'elapsed_seconds':.1}
        actual=ci.public_summary([row],['GATE_FAILED'],True)
        self.assertFalse(actual['passed']);self.assertTrue(actual['complete'])
        self.assertEqual(actual['commands'][0]['stage'],'go-vet')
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
            jobs="'--jobs=4'," if stage in ('foundation','deploy') else ''
            self.assertIn(f"['python3','scripts/dev/unittest_outcomes.py',{jobs}'tests/{stage}',str(run/'{stage}-outcomes.json')]",source)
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
        self.assertLess(record['fixture_seconds'].get('test_sample.Quick',0),0.19)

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

    def test_a_fixture_under_a_millisecond_is_not_listed(self):
        # Written times, not measured ones: on a busy computer an empty fixture took 13 ms (26 December 2026).
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'deploy-outcomes.json').write_text(json.dumps({'tests':{'t.C.test_ok':{'seconds':1}},'fixtures':{'t.Quick':0.0004,'t.Short':0.001,'t.Slow':0.5}}))
            self.assertEqual(json.loads(ci.times_line('deploy',Path(folder),ROOT))['fixture_seconds'],{'t.Short':0.001,'t.Slow':0.5})

    def test_private_keys_and_values_that_are_not_seconds_never_leave_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'deploy-outcomes.json'
            path.write_text(json.dumps({'tests':{'PRIVATE value':{'seconds':1},'t.C.test_text':{'seconds':'PRIVATE'},
                't.C.test_bool':{'seconds':True},'t.C.test_negative':{'seconds':-1},'t.C.test_nan':{'seconds':float('nan')},
                't.C.test_ok':{'seconds':1.23456,'outcome':'PRIVATE'},'t.C.test_bare':'PRIVATE'},'fixtures':{'PRIVATE x':2,'t.C':'PRIVATE'}}))
            self.assertEqual(json.loads(ci.times_line('deploy',Path(folder),ROOT)),
                             {'operation':'foundation_ci','stage':'deploy','test_seconds':{'t.C.test_ok':1.235},'fixture_seconds':{},'skipped':[]})
            for text in ('not json','[]','{"tests":1}','{"tests":{}}',''):
                path.write_text(text)
                self.assertIsNone(ci.times_line('deploy',Path(folder),ROOT),text)
            self.assertIsNone(ci.times_line('performance',Path(folder),ROOT))

    def test_every_skipped_test_is_named_and_never_its_reason_and_an_empty_list_says_none_was(self):
        source="""import unittest
class Ran(unittest.TestCase):
    def test_runs(self):pass
    @unittest.skip('PRIVATE reason')
    def test_decorated(self):pass
    def test_inside(self):self.skipTest('PRIVATE reason')
class Whole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):raise unittest.SkipTest('PRIVATE reason')
    def test_never(self):pass
"""
        with tempfile.TemporaryDirectory() as folder:
            code,path=run_outcomes(Path(folder),source)
            self.assertEqual(code,0)
            line=ci.times_line('foundation',Path(folder),ROOT)
            self.assertNotIn('PRIVATE',line)
            self.assertEqual(json.loads(line)['skipped'],['test_sample.Ran.test_decorated','test_sample.Ran.test_inside','test_sample.Whole'])
            run_outcomes(Path(folder),'import unittest\nclass Ran(unittest.TestCase):\n    def test_runs(self):pass\n')
            self.assertEqual(json.loads(ci.times_line('foundation',Path(folder),ROOT))['skipped'],[])
            path.write_text(json.dumps({'tests':{'setUpClass (PRIVATE value)':{'outcome':'skipped'},'t.C.test_x':{'outcome':'skipped','seconds':0}}}))
            self.assertEqual(ci.python_skips(path),['t.C.test_x'])

class SideBySideTest(unittest.TestCase):
    """--jobs: every file of the folder in a process of its own, and one record that hides none of them."""
    def outcomes(self,**files):
        with tempfile.TemporaryDirectory() as folder:
            for name,source in files.items():(Path(folder)/f'{name}.py').write_text(source)
            destination=Path(folder)/'deploy-outcomes.json'
            done=subprocess.run([sys.executable,str(ROOT/'scripts/dev/unittest_outcomes.py'),'--jobs=2',folder,str(destination)],capture_output=True,text=True,timeout=60)
            return done,json.loads(destination.read_text())

    CASE='import os,unittest\nclass C(unittest.TestCase):\n    def test_x(self):{}\n'

    def test_the_record_holds_every_file(self):
        slow='import time,unittest\nclass C(unittest.TestCase):\n    @classmethod\n    def setUpClass(cls):time.sleep(0.2)\n    def test_x(self):self.skipTest("reason")\n'
        done,record=self.outcomes(test_a=self.CASE.format('pass'),test_b=slow,test_c=self.CASE.format('pass'),helper='raise SystemExit(1)')
        self.assertEqual((done.returncode,{name:row['outcome'] for name,row in record['tests'].items()}),
                         (0,{'test_a.C.test_x':'ok','test_b.C.test_x':'skipped','test_c.C.test_x':'ok'}),done.stderr)
        self.assertGreaterEqual(record['fixtures']['test_b.C'],0.19)

    def test_one_file_that_fails_dies_or_holds_no_test_fails_the_run_and_the_others_are_kept(self):
        for name,source in {'fails':self.CASE.format('self.fail("why")'),'dies':self.CASE.format('os._exit(0)'),'empty':'','broken':'import nothing_here'}.items():
            with self.subTest(name):
                done,record=self.outcomes(test_a=self.CASE.format('pass'),test_b=source)
                self.assertEqual((done.returncode,record['tests']['test_a.C.test_x']['outcome']),(1,'ok'))
                if name=='fails':self.assertIn('why',done.stderr);self.assertEqual(record['tests']['test_b.C.test_x']['outcome'],'failed')

    def test_a_folder_without_tests_fails(self):
        self.assertEqual(self.outcomes()[0].returncode,1)

class NodeTimesTest(unittest.TestCase):
    def test_skipped_tests_are_given_by_place_and_the_list_is_there_when_empty(self):
        source="""import {test} from 'node:test';
test('runs',()=>{});
test.skip('PRIVATE skipped',()=>{});
test('PRIVATE option',{skip:'PRIVATE reason'},()=>{});
test('PRIVATE inside',t=>t.skip('PRIVATE reason'));
test('PRIVATE silent',t=>t.skip(''));
test('not skipped',{skip:false},()=>{});
"""
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve();(root/'tests/performance').mkdir(parents=True);(root/'scripts/dev').mkdir(parents=True)
            shutil.copy(ROOT/'scripts/dev/node_times_reporter.mjs',root/'scripts/dev')
            file=root/'tests/performance/sample.test.mjs'
            def line_of(text):
                file.write_text(text)
                done=subprocess.run(ci.timed_node(root,'performance-node-1','--test','tests/performance/sample.test.mjs'),cwd=root,capture_output=True,text=True,timeout=60)
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                return ci.times_line('performance-node-1',root,root)
            line=line_of(source)
            self.assertNotIn('PRIVATE',line)
            self.assertNotIn('PRIVATE',(root/'performance-node-1-times.jsonl').read_text())
            self.assertEqual(json.loads(line)['skipped'],[['tests/performance/sample.test.mjs',n] for n in (3,4,5,6)])
            self.assertEqual(len(json.loads(line)['test_seconds']),6)
            self.assertEqual(json.loads(line_of("import {test} from 'node:test';\ntest('runs',()=>{});\n"))['skipped'],[])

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
            argv=ci.timed_node(root,'performance-node-1','--test','tests/performance/sample.test.mjs')
            done=subprocess.run(argv,cwd=root,capture_output=True,text=True,timeout=60)
            line=ci.times_line('performance-node-1',root,root)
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

VERSION_OUTPUT={'go':'go version go1.27.5 darwin/arm64\n','node':'v24.16.0\n','npm':'11.13.0\n'}

def tool_of(argv):
    """The tool whose version argv asks for, or None for a stage."""
    if argv[1:]==['version']:return 'go'
    if argv[1:]==['--version']:return argv[0]

def run_main(argv,exit_code=0,versions=VERSION_OUTPUT,rewrite_types=False):
    """ci.main over a temporary checkout in which no command really runs: what it returned, printed and started."""
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder).resolve();generated=root/'apps/web/src/api-schema.d.ts'
        shards=['tests/performance/'+name for names in ci.SHARDS.values() for name in names]
        for name in ['apps/web/src/api-schema.d.ts','tests/map/a.test.mjs','scripts/testing/browser_scopes.mjs',*shards]:
            (root/name).parent.mkdir(parents=True,exist_ok=True);(root/name).write_text('')
        started=[]
        def owned(command,**_):
            started.append(command)
            tool=tool_of(command)
            if tool:return subprocess.CompletedProcess(command,0,versions[tool],'')
            if rewrite_types:generated.write_text(str(len(started)))
            if 'scripts/dev/unittest_outcomes.py' in command:
                Path(command[-1]).write_text(json.dumps({'tests':{'t.C.test_x':{'outcome':'failed','seconds':2}},'fixtures':{}}))
            for option in command:
                if option.startswith('--test-reporter-destination=') and option.endswith('.jsonl'):
                    file=next(a for a in command if a.endswith(('.test.mjs','browser_scopes.mjs')))
                    Path(option.split('=',1)[1]).write_text(json.dumps({'file':str(root/file),'line':1,'seconds':3}))
            return subprocess.CompletedProcess(command,exit_code,'','')
        printed=io.StringIO()
        sha=lambda path:path.read_text() if path==generated else 'x'
        with mock.patch.multiple(ci,ROOT=root,__file__=str(root/'scripts/dev/ci.py'),owned_run=owned,sha=sha,install_cancellation=lambda:None),redirect_stdout(printed):
            code=ci.main(argv)
        lines=printed.getvalue().splitlines()
        records=[json.loads(line) for line in lines if line.startswith('{"')]
        run=next((root/'evidence/P03/ci-runs').iterdir())
        return {'code':code,'lines':lines,'records':records,'started':started,
                'stages':[r['stage'] for r in records if 'exit_code' in r],
                'tools':[tool_of(command) for command in started if tool_of(command)],
                'summary':json.loads((run/'public-summary.json').read_text()),
                'report':json.loads((run/'report.json').read_text())}

class GroupsTest(unittest.TestCase):
    def test_every_stage_is_in_exactly_one_group_and_every_group_has_stages(self):
        grouped=[stage for stages in ci.GROUPS.values() for stage in stages]
        self.assertEqual(sorted(grouped),sorted(ci.STAGES))
        self.assertEqual(len(set(ci.STAGES)),len(ci.STAGES))
        self.assertEqual([name for name,stages in ci.GROUPS.items() if not stages],[])
        self.assertEqual(sorted(ci.GROUP_TOOLS),sorted(ci.GROUPS))
        self.assertTrue(set(ci.BUDGETS)|set(ci.NODE_STAGES)<=set(ci.STAGES))

    def test_the_http_contract_check_runs_with_the_race_tests_it_reads_and_after_them(self):
        self.assertIn('go-race',ci.GROUPS['go'])
        self.assertIn('http-contract',ci.GROUPS['go'])
        stages=run_main(['--group','go'])['stages']
        self.assertLess(stages.index('go-race'),stages.index('http-contract'))

    def test_every_node_performance_test_file_is_in_exactly_one_shard(self):
        folder=ROOT/'tests/performance'
        listed=[name for names in ci.SHARDS.values() for name in names]
        self.assertEqual(sorted(listed),sorted(path.relative_to(folder).as_posix() for path in folder.rglob('*.test.mjs')))
        for shard in ci.SHARDS:
            self.assertEqual(ci.GROUPS[shard],(shard,))
            self.assertIn(shard,ci.TIMED_NODE_STAGES)
            self.assertIn(shard,ci.NODE_STAGES)

    def test_each_shard_runs_its_own_files_one_at_a_time(self):
        for shard,files in ci.SHARDS.items():
            done=run_main(['--group',shard])
            command=done['started'][-1]
            self.assertEqual([a for a in command if a.endswith('.test.mjs')],['tests/performance/'+name for name in files])
            self.assertIn('--test-concurrency=1',command)

    def test_no_option_runs_every_stage_once_in_order_after_checking_every_tool(self):
        done=run_main([])
        self.assertEqual(done['code'],False)
        self.assertEqual(done['stages'],list(ci.STAGES))
        self.assertEqual(done['tools'],['go','node','npm'])
        self.assertEqual(len(done['started']),len(ci.STAGES)+3)
        self.assertEqual([c['stage'] for c in done['summary']['commands']],list(ci.STAGES))
        self.assertEqual((done['summary']['complete'],done['summary']['passed']),(True,True))

    def test_a_group_runs_its_own_stages_and_checks_only_the_tools_it_uses(self):
        tools={'quick':['go','node','npm'],'go':['go','node'],'web':['node','npm'],'performance':['node'],
               **{shard:['node'] for shard in ci.SHARDS}}
        for name,stages in ci.GROUPS.items():
            done=run_main(['--group',name])
            self.assertEqual(done['stages'],[stage for stage in ci.STAGES if stage in stages],name)
            self.assertEqual(done['tools'],tools[name],name)
            self.assertEqual(len(done['started']),len(stages)+len(tools[name]),name)
            self.assertEqual((done['code'],done['summary']['complete'],done['report']['group']),(False,True,name),name)

    def test_a_tool_of_another_version_stops_the_groups_that_use_it_before_any_stage(self):
        for tool in ci.VERSIONS:
            for name in [None,*ci.GROUPS]:
                done=run_main(['--group',name] if name else [],versions={**VERSION_OUTPUT,tool:'0.0.1\n'})
                uses=name is None or tool in ci.GROUP_TOOLS[name]
                self.assertEqual(done['code'],uses,(tool,name))
                if not uses:continue
                self.assertEqual(done['stages'],[],(tool,name))
                self.assertEqual([command for command in done['started'] if not tool_of(command)],[])
                self.assertEqual(done['summary']['error_codes'],['TOOLCHAIN_MISMATCH'])
                self.assertEqual((done['summary']['complete'],done['summary']['passed']),(False,False))
                self.assertIn({'operation':'foundation_ci','toolchain':tool,'error':'TOOLCHAIN_MISMATCH'},done['records'])

    def test_an_unknown_group_fails_and_nothing_runs(self):
        for argv in (['--group','nope'],['--group','performance-node'],['--group',''],['--gro','go']):
            with self.subTest(argv=argv),tempfile.TemporaryDirectory() as folder,mock.patch('sys.stderr',io.StringIO()):
                # A temporary ROOT, so that a run which wrongly starts writes nothing into this checkout.
                with mock.patch.multiple(ci,ROOT=Path(folder),owned_run=mock.DEFAULT,install_cancellation=mock.DEFAULT) as patched:
                    with self.assertRaises(SystemExit) as stopped:ci.main(argv)
                self.assertEqual(stopped.exception.code,2)
                patched['owned_run'].assert_not_called()
                self.assertEqual(list(Path(folder).iterdir()),[])

    def test_generated_type_drift_is_judged_only_where_api_types_runs(self):
        for name in [None,*ci.GROUPS]:
            done=run_main(['--group',name] if name else [],rewrite_types=True)
            drifts=name in (None,'web')
            self.assertEqual(done['code'],drifts,name)
            self.assertEqual(done['summary']['error_codes'],['GENERATED_SCHEMA_DRIFT'] if drifts else [],name)

class MainPrintsTimesTest(unittest.TestCase):
    def test_every_suite_prints_its_times_when_every_stage_fails_and_stage_lines_still_parse(self):
        sys.path.insert(0,str(ROOT/'scripts/deploy'))
        import pipeline_report
        done=run_main([],exit_code=1)
        self.assertTrue(done['code'])
        timed=[r['stage'] for r in done['records'] if 'test_seconds' in r]
        self.assertEqual(timed,[stage for stage in ci.STAGES if stage in ci.UNITTEST_STAGES+ci.TIMED_NODE_STAGES])
        seconds,failed=pipeline_report.ci_stages('\n'.join('2026-12-22T00:00:00Z '+line for line in done['lines']),'2026-12-22T00:00:00Z')
        self.assertEqual(list(seconds),list(ci.STAGES));self.assertEqual(failed,list(ci.STAGES))

if __name__=='__main__':unittest.main()
