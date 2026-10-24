"""Permit only the retained, exact screenshot-capture timeout delta."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def capture_drift(inputs):
 changes=json.loads((ROOT/'evidence/P09/directions-development/capture-budget-change.json').read_text())['changes'];found={}
 for n,h in inputs.items():
  current=sha(ROOT/n)
  if current==h:continue
  change=changes.get(n)
  if not change or h!=change['before'] or current!=change['after']:raise ValueError('unapproved input drift '+n)
  before=(ROOT/change['snapshot']).read_text();after=(ROOT/n).read_text()
  if sha(ROOT/change['snapshot'])!=h or before.count(change['old'])!=1 or before.replace(change['old'],change['new'])!=after:raise ValueError('capture delta changed '+n)
  found[n]=change
 return found
def checked(path):
 d=json.loads(path.read_text())
 if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('failed report '+str(path))
 drift=capture_drift(d['inputs_sha256'])
 if any(sha(path.parent/n)!=h for n,h in d['artifacts_sha256'].items()):raise ValueError('artifact drift '+str(path))
 if drift:
  d={**d,'inputs_sha256':{n:sha(ROOT/n) for n in d['inputs_sha256']},'capture_only_revalidation':drift}
 return d
