#!/usr/bin/env python3
"""Keep verified public maps implementation distinct from full dependency acceptance."""
from pathlib import Path
import datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def main():
 proofpath=ROOT/'evidence/P07/P07-W04/manifest.json';statepath=ROOT/'execution/STATE.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';recordpath=ROOT/'scripts/postalexplorer/record.py'
 proof=json.loads(proofpath.read_text());state=json.loads(statepath.read_text());tracker=json.loads(trackerpath.read_text());work={w['id']:w for w in tracker['work_packages']}
 assert work['P06-W04']['status']=='in_progress' and work['P06-W04']['maps_implementation']['status']=='verified'
 assert work['P07-W04']['status']=='locally_verified'
 assert not evidence_errors(ROOT,proof,proof['inputs_sha256'])
 audit=ROOT/'evidence/P07/explorer-classification'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit.mkdir(parents=True)
 for p in [proofpath,statepath,trackerpath,recordpath]:shutil.copyfile(p,audit/p.name)
 s=recordpath.read_text().replace("state['work_packages']['P07-W04']=dict(id='P07-W04',status='locally_verified',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,implementation_completed_at_utc=now,scope=scope)","maps=dict(status='verified',scope=scope+' Full work-package acceptance waits for the original P06-W04 dependency and every original acceptance gate.',evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)\n state['work_packages']['P07-W04']=dict(id='P07-W04',status='in_progress',maps_implementation=maps,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs)")
 s=s.replace("work['P07-W04'].update(status='locally_verified',implementation_completed_at_utc=now,last_validated_at_utc=now,execution_note=scope+' Full original scenarios, actual-source/W05 and production gates stay open.')","work['P07-W04'].update(status='in_progress',maps_implementation=maps,last_validated_at_utc=now,execution_note=scope+' Full P06-W04 dependency, original scenarios, actual-source/W05 and production gates stay open.')")
 s=s.replace("accepted='P07-W04 local synthetic public explorer'","accepted='P07-W04 verified public maps implementation slice'")
 recordpath.write_text(s)
 now=dt.datetime.now(dt.timezone.utc).isoformat();scope='Verified public postal explorer maps implementation slice: PIN search/map selection, canonical release-pinned pages/highlights, exact edge/corner lists, keyboard controls, coverage/failure states and stale-response/picker guards on tiny authored fixtures. Full work-package acceptance waits for the original P06-W04 dependency and every original gate.'
 maps=dict(status='verified',scope=scope,evidence_path=str(proofpath.relative_to(ROOT)),verified_at_utc=state['work_packages']['P07-W04']['implementation_completed_at_utc'])
 row=state['work_packages']['P07-W04'];row.update(status='in_progress',maps_implementation=maps);row.pop('implementation_completed_at_utc',None);row.pop('scope',None)
 work['P07-W04'].update(status='in_progress',maps_implementation=maps,last_validated_at_utc=now,execution_note=scope);work['P07-W04'].pop('implementation_completed_at_utc',None)
 context=dict(status='passed',reason='The full dependency validator correctly rejected locally_verified P07-W04 while its full P06-W04 predecessor is in progress. The maps-first policy allows this verified predecessor maps slice to support explorer engineering; it does not close full work-package dependencies. Correct the classification to in_progress + maps_implementation.verified without changing dependency rules, application code, test outcomes, scenarios, active releases or private/authentication gates.',changed_input=dict(path=str(recordpath.relative_to(ROOT)),before=proof['inputs_sha256'][str(recordpath.relative_to(ROOT))],after=sha(recordpath)),previous_proof=str((audit/'manifest.json').relative_to(ROOT)))
 write(audit/'context.json',context)
 proof['scope']=scope;proof['finished_at_utc']=now;proof['command']=[sys.executable,*sys.argv]
 proof['inputs_sha256'].update({str(recordpath.relative_to(ROOT)):sha(recordpath),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),str((audit/'context.json').relative_to(ROOT)):sha(audit/'context.json')})
 proof['artifacts'] += [dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in audit.iterdir() if p.is_file()]
 proof['limitations'].append(context['reason'])
 assert not evidence_errors(ROOT,proof,proof['inputs_sha256'])
 row['input_sha256']=proof['inputs_sha256'];write(proofpath,proof);write(statepath,state);write(trackerpath,tracker)
 print(json.dumps(dict(status='passed',evidence=str((audit/'context.json').relative_to(ROOT)))))
if __name__=='__main__':main()
