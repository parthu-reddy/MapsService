import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('client_evidence',Path(__file__).resolve().parents[2]/'scripts/performance/client_evidence.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class ClientContext(unittest.TestCase):
 def test_affected_dimensions_and_integrity_veto_old_approval(self):
  measurements=[{'phase':'B','heap':42,'network_ms':100}]
  context={k:k+'-B' for k in ['server_sources','renderer','styles','data','browser','workload']};context['measurements_sha256']=module.digest(measurements)
  evidence=dict(status='passed',errors=[],context=context.copy(),correctness=True,measurements=measurements)
  self.assertTrue(module.evaluate(evidence,context)['eligible']);self.assertFalse(module.evaluate(evidence,context)['capacity_rated'])
  for field in context:
   changed=context.copy();changed[field]='changed';self.assertFalse(module.evaluate(evidence,changed)['eligible'],field)
  for field,value in [('correctness',False),('errors',['ACL']),('measurements',[]),('status','failed')]:
   changed={**evidence,field:value};self.assertFalse(module.evaluate(changed,context)['eligible'])
