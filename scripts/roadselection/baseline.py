from pathlib import Path
import datetime as dt,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 out=ROOT/'evidence/P10/road-selection-baseline'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 state=json.loads((ROOT/'execution/STATE.json').read_text());names=set(['AGENTS.md','PROGRESS.md','phased-plan/README.md','execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json','Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']);proofs={}
 for group in ['work_packages','scenarios']:
  for k,row in state[group].items():
   if not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text());names.update(m['inputs_sha256']);proofs[row['evidence_path']]=sha(p)
 for n in names:
  p=ROOT/n;q=out/'inputs'/(n+'.snapshot' if n.endswith('.go') else n);q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
 for n in proofs:
  q=out/'proofs'/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,q)
 uploads={str(p.relative_to(ROOT)):sha(p) for folder in ['phased-plan','research-report-supplemental-plan'] for p in (ROOT/folder).rglob('*') if p.is_file() and ('resources' in p.parts or folder.startswith('research'))}
 report=dict(status='passed',inputs_sha256={n:sha(ROOT/n) for n in names},proofs_sha256=proofs,preserved_uploads_supplement=uploads)
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(out.relative_to(ROOT))
if __name__=='__main__':main()
