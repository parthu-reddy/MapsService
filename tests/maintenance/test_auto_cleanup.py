import os
"""Coordinator delegation/refusal contracts; real deletion stays in existing suites."""
from pathlib import Path
import importlib.util,json,tempfile,unittest,contextlib,io,types
from unittest.mock import patch

# Resolved, so paths have no symlinked prefix (macOS /var -> /private/var) on any platform.
REAL_TMP = os.path.realpath(tempfile.gettempdir())
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('auto_cleanup',ROOT/'scripts/maintenance/auto_cleanup.py');auto=importlib.util.module_from_spec(spec);spec.loader.exec_module(auto)

class AutomaticCleanupSafety(unittest.TestCase):
 def root(self,folder):
  root=Path(folder);(root/'.tools').mkdir()
  for name in ['auto_cleanup','cleanup','reclaim_builds','audit_builds','cleanup_images']:
   p=root/'scripts/maintenance'/(name+'.py');p.parent.mkdir(parents=True,exist_ok=True);p.write_text('# owned test fixture\n')
  return root
 def test_proposal_never_admits_unpassed_or_nonallowlisted_paths(self):
  valid={'status':'passed','apply':False,'filesystem':[{'action':'proposed','path':'.tools/go-cache'}]}
  self.assertEqual(auto.proposal(ROOT,valid)['items'],[{'relative_path':'.tools/go-cache'}])
  for receipt in [{**valid,'status':'failed'},{**valid,'apply':True},{**valid,'filesystem':[{'action':'proposed','path':'evidence'}]}]:
   with self.assertRaises(ValueError):auto.proposal(ROOT,receipt)
 def test_healthy_or_busy_host_does_not_delegate_cleanup(self):
  for free,busy,expected in [(30*2**30,[],'not_needed'),(5*2**30,[4444],'deferred_busy')]:
   with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
    root=self.root(folder)
    with patch.object(auto,'ROOT',root),patch.object(auto,'__file__',str(root/'scripts/maintenance/auto_cleanup.py')),patch.object(auto.sys,'argv',['auto_cleanup.py','--apply']),patch.object(auto.shutil,'disk_usage',return_value=types.SimpleNamespace(free=free)),patch.object(auto.cleanup,'busy_processes',return_value=busy),patch.object(auto,'owned_run') as runner,contextlib.redirect_stdout(io.StringIO()):
     self.assertFalse(auto.main());runner.assert_not_called()
    state=json.loads((root/'.tools/maintenance-auto-state.json').read_text());self.assertEqual(state['status'],expected)
 def test_failed_audit_receipt_cannot_reach_apply(self):
  with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
   root=self.root(folder);receipt=root/'evidence/maintenance/cleanup-runs/owned/report.json';receipt.parent.mkdir(parents=True);receipt.write_text('{"status":"failed","apply":false}')
   result=types.SimpleNamespace(returncode=0,stdout=json.dumps({'status':'passed','evidence':str(receipt)}),stderr='')
   with patch.object(auto,'ROOT',root),patch.object(auto,'__file__',str(root/'scripts/maintenance/auto_cleanup.py')),patch.object(auto.sys,'argv',['auto_cleanup.py','--apply']),patch.object(auto.shutil,'disk_usage',return_value=types.SimpleNamespace(free=5*2**30)),patch.object(auto.cleanup,'busy_processes',return_value=[]),patch.object(auto,'owned_run',return_value=result) as runner,contextlib.redirect_stdout(io.StringIO()):
    self.assertTrue(auto.main());self.assertEqual(runner.call_count,1)
   report=json.loads(next((root/'evidence/maintenance/automatic-cleanup').glob('*/report.json')).read_text());self.assertEqual(report['errors'],['unpassed_audit']);self.assertFalse((root/'.tools/go-cache').exists())
 def assert_child_deferred(self,cause,expected):
  with tempfile.TemporaryDirectory(dir=REAL_TMP) as folder:
   root=self.root(folder);results=[]
   for i,data in enumerate([{'status':'passed','apply':False,'filesystem':[]},{'status':'passed','apply':True},{'status':'passed','groups':[{'owned':'fixture'}]},{'status':'failed','errors':[cause]} ]):
    p=root/'evidence/maintenance/owned'/str(i)/'report.json';p.parent.mkdir(parents=True);p.write_text(json.dumps(data));results.append(types.SimpleNamespace(returncode=1 if i==3 else 0,stdout=json.dumps({'status':data['status'],'evidence':str(p)}),stderr=''))
   with patch.object(auto,'ROOT',root),patch.object(auto,'__file__',str(root/'scripts/maintenance/auto_cleanup.py')),patch.object(auto.sys,'argv',['auto_cleanup.py','--apply']),patch.object(auto.shutil,'disk_usage',return_value=types.SimpleNamespace(free=5*2**30)),patch.object(auto.cleanup,'busy_processes',return_value=[]),patch.object(auto,'owned_run',side_effect=results) as runner,contextlib.redirect_stdout(io.StringIO()):
    self.assertFalse(auto.main());self.assertEqual(runner.call_count,4)
   report=json.loads(next((root/'evidence/maintenance/automatic-cleanup').glob('*/report.json')).read_text());self.assertEqual(report['status'],expected);self.assertEqual(report['deferred_stage'],'duplicate-apply');self.assertEqual(report['receipts'][-1]['status'],'failed');self.assertEqual(report['errors'],[])
 def test_workspace_becoming_busy_stops_after_partial_cleanup_without_more_stages(self):
  self.assert_child_deferred('active_workspace_runner','deferred_busy')
 def test_incomplete_visibility_defers_without_waiving_inspection(self):
  for cause in ['process_visibility_incomplete','open_file_visibility_incomplete']:
   with self.subTest(cause=cause):self.assert_child_deferred(cause,'deferred_inspection')

if __name__=='__main__':unittest.main()
