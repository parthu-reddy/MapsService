#!/usr/bin/env python3
"""Record verified OG07 engineering scope without closing original scenarios."""
from pathlib import Path
import argparse,json
from record import NOTE,NEXT
ROOT=Path(__file__).resolve().parents[2]
OWNER=ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--receipt',type=Path,required=True);a=ap.parse_args();receipt=json.loads(a.receipt.read_text());assert receipt['status']=='passed'
 state=json.loads((ROOT/'execution/STATE.json').read_text());proof=state['release_set_evidence'];reg=json.loads((ROOT/proof['regressions']).read_text());ci=json.loads((ROOT/reg['reports']['ci']).read_text());index=next(i for i,c in enumerate(ci['commands']) if '-race' in c['argv']);tests=[]
 for line in (ROOT/reg['reports']['ci']).parent.joinpath(str(index)+'.stdout').read_text().splitlines():
  try:d=json.loads(line)
  except ValueError:continue
  if isinstance(d,dict) and d.get('Action')=='pass' and d.get('Test') and '/' not in d['Test']:tests.append(d['Test'])
 count=len(tests)
 paragraph=f'''The P13-W01 unmounted release-domain engineering slice is verified: 21 required
component descriptors and checksummed bounded payloads; exact dependency and
source-skew gates; distinct current publisher review; atomic whole-set CAS
publish/revert and rejection withdrawal; durable receipts/audit/outbox.

All 16 native inventories, independent schema checks and actual database/process
restart pass, including publisher backend termination before commit, concurrent
publishers, current authority, quotas and service-role isolation. The 23-migration
database, ingestion-job/metadata prerequisites, catalogue, permissions/controls,
{count} Go race methods, 70 fresh foundation browser checks, eight lifecycle and
five packaging cases pass. The 850 unchanged feature-browser checks retain their
P12-W05 historical scope; no rendered release publisher journey was added.

[Canonical proof](evidence/P13/P13-W01/manifest.json) and
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain exact inputs/artifacts, first failures, selective attempts and
{receipt['refreshed_predecessor_proofs']} versioned predecessor proofs.

Native source/component decoders and registry admission adapters, product identity/
mounting, actual serving pools/client pinning, full original scenarios, source/
India/operator, physical-device and production acceptance remain open. Synthetic
payloads establish checksum/dependency contracts only. Original sources/scenario
outcomes, uploads and active resources/releases remain preserved. No immediate
human upload or whole-unit lessons is due.

{NEXT.replace('Continue ','Next safe maps work is ',1)}
'''
 p=ROOT/'PROGRESS.md';s=p.read_text().replace('## Current checkpoint — P12-W05','## Previous checkpoint — P12-W05',1);s=s.replace('# Implementation progress\n','# Implementation progress\n\n## Current checkpoint — P13-W01 compatible release sets (22 October 2026)\n\n'+paragraph,1);p.write_text(s)
 p=ROOT/'README.md';s=p.read_text();start=s.index('P12-W05 / OG25');end=s.index('\nImplementation follows',start);s=s[:start]+'''P13-W01 / OG07 compatible release-set domain engineering is verified with 16
native inventories, real restart, current required regressions and 70 fresh
foundation browser checks. Real source/component adapters, authenticated publisher
journeys, serving pools/client pinning and full original/production acceptance
remain open. See [PROGRESS.md](PROGRESS.md) and the
[canonical proof](evidence/P13/P13-W01/manifest.json).
'''+NEXT.replace('Continue ','Next safe maps work is ',1)+'\n'+s[end:];p.write_text(s)
 p=ROOT/'phased-plan/README.md';s=p.read_text().replace('Next: P13-W01 / OG07 compatible release-set manifests and atomic active pointers;', 'P13-W01 / OG07 compatible release-set domain engineering is verified with 16 native inventories/restart and current required regressions. Next: P13-W03 serving pools/client pinning; P13-W02 remains source-admission-gated;',1);s=s.replace('## Current execution checkpoint — P12-W05','## Previous execution checkpoint — P12-W05',1);idx=s.index('## Previous execution checkpoint — P12-W05');s=s[:idx]+'## Current execution checkpoint — P13-W01 (22 October 2026)\n\n'+paragraph.replace('(evidence/','(../evidence/').replace('(phased-plan/','(')+'\n'+s[idx:];old='Next safe maps work is P13-W01 / OG07 compatible release-set manifests and atomic active pointers, using exact P04-W05/P10-W01 maps prerequisites. Identity/session, further languages/source/corpus follow-up and full original acceptance stay deferred. Physical-device/source/operator/production gates remain open. P13-W01 has not started.';s=s.replace(old,NEXT.replace('Continue ','Next safe maps work is ',1),1);p.write_text(s)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';s=p.read_text();s=s.replace(old,'P13-W01 unmounted release-domain engineering is verified with 16 native inventories, actual restart and current required regressions. '+NEXT.replace('Continue ','Next safe maps work is ',1));s=s.replace('Read the OG07 owner and exact prerequisite evidence before implementation.','Read the OG07 owner and exact P13-W01/P09-W01/P06-W06 prerequisite evidence before P13-W03 implementation.');p.write_text(s)
 p=OWNER/'plan.md';s=p.read_text().replace('**Status:** planned; implementation not started.','**Status:** in progress; P13-W01 domain engineering verified; full original/product acceptance remains open.',1).replace('## Outcome and ownership','[Current engineering implementation and limits](implementation.md). P13-W02–W06 have not started.\n\n## Outcome and ownership',1);p.write_text(s)
 p=OWNER/'checklist.md';s=p.read_text().replace('**State:** planned; no application result is claimed.','**State:** P13-W01 unmounted domain engineering verified; full original/source/operator/product acceptance remains open.',1).replace('- [ ] Read the current folder','- [x] Read the current folder',1);s=s.replace('## Work packages','''## Verified P13-W01 engineering slice

- [x] Strict required 21-component manifest/schema and exact dependency/skew checks.
- [x] Operator-owned immutable descriptors/checksummed payloads; service admission isolation.
- [x] Distinct current publisher review and atomic whole-set CAS publish/revert.
- [x] Rejection withdrawal, explicit republish, durable actor-scoped receipts/audit/outbox.
- [x] Sixteen native inventories, schema checks, interruption and real DB/process restart.
- [x] Current required regressions and 70 fresh foundation browser checks; feature UI unchanged.
- [x] Preserve sources/scenario outcomes, active resources/releases, historical proofs and failures.
- [ ] Actual source/component adapters/native decoding, product identity/publisher mounting and full original scenarios.
- [ ] Pools/client pinning, builds/rebinding, rolling upgrades, retention and full drills in W02–W06.

## Work packages''',1);p.write_text(s)
 p=OWNER/'validation.md';s=p.read_text().replace('**Execution status:** not run. All outcomes are expected future assertions.','**Execution status:** P13-W01 unmounted domain engineering verified in the supporting scope recorded in [implementation.md](implementation.md). The 28 full original procedures and their statuses below remain open, including native artifact adapters, independent-client rendering, actual service sampling, source/operator and authenticated product acceptance.',1);s=s.replace('| P13-W01 | Mixed incompatible postal/adjacency/graph/style combinations cannot activate | Not run |','| P13-W01 | Mixed incompatible postal/adjacency/graph/style combinations cannot activate | Supporting 16-inventory synthetic domain proof verified; full original acceptance open |',1);p.write_text(s)
 p=OWNER/'implementation.md';s=p.read_text().replace('**State:** implementation and native verification in progress; no acceptance yet.','**State:** verified in unmounted engineering scope; full P13-W01/OG07 and all original scenario outcomes remain open.',1);s+='\n## Verified evidence and remaining boundary\n\n'+paragraph.replace('(evidence/','(../../../evidence/').replace('(phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)','(implementation.md)')+f'''\n- [Current native report](../../../{proof['native']}) retains all 16 inventories, source/SQL/binary/image hashes, bounded owned resource configuration and real restart. The registry contains independently authored synthetic descriptors and actual checksummed fixture bytes, not native decoded source artifacts.
- [Current required regressions](../../../{proof['regressions']}) retains exact child reports and attempts. `python3 scripts/releases/regress.py --resume <report>` reuses only passed children with exact inputs/artifacts.
- [Acceptance composition](../../../{a.receipt.as_posix()}) preserves {receipt['refreshed_predecessor_proofs']} prior canonical proofs and three explicit shared-file diffs. Existing migration SQL 0001–0022 and application/UI behavior are unchanged.
- Reusable commands: `make releases-test`; `python3 scripts/releases/regress.py`; `python3 scripts/releases/finalize.py --baseline <absolute baseline>`.

The source registry is a trusted operator interface. A descriptor's matching hashes
cannot prove native schema/engine/asset semantics, source rights or quality. Real
admission adapters must establish that evidence independently. Actual services
are unmounted and retain their previous release state. Artifact admission changes
are operator-only and require rejecting affected sets before withdrawal; readmission
requires fresh review and explicit publication. The domain does not implement
security-state disaster reconciliation or overwrite private user rows.
''';p.write_text(s)
 human=OWNER/'HumanResponsibility';(human/'resources').mkdir(parents=True,exist_ok=True);(human/'resources/.gitkeep').touch()
 (human/'human-responsibility.md').write_text('''# OG07 human responsibilities

No immediate upload or operator action is needed for P13-W01 synthetic engineering.
Real release publication remains unavailable until agent-owned component/source
admission and serving integrations are implemented and verified. This checklist
tracks later human gates; it does not ask the user to replace agent implementation.

When real publication is prepared:

1. Complete the existing OG02/OG06 source rights, exact-version quality and source
   admission responsibilities. Preserve their canonical admission receipts; do not
   treat existing uploads or this fixture registry as admission.
2. Review the agent-produced exact release inventory (all 21 component releases,
   descriptor/payload hashes, source UTC times, explicit maximum skew and native
   component compatibility/QA evidence). Record the approved inventory SHA-256,
   review decision, reviewer and UTC date in `resources/release-review.md`.
3. Confirm the target deployment, allowed publication authority, measured resource
   budget and recovery/retention window in `resources/operator-release-approval.md`.
   Keep credentials, tokens, DSNs and keys out of all documents/uploads.

Missing outputs block real admission/publication, production acceptance and the
corresponding W02/W06 operations. They do not block independent synthetic maps
engineering. Agents inspect supplied files, retain originals, record SHA-256 and
any implementation copy path in the adjacent checklist, and assess validation and
admission separately from receipt. No real release can be inferred from a receipt.
''')
 (human/'checklist.md').write_text('''# OG07 responsibility checklist

- [x] No immediate human resource needed for the verified P13-W01 synthetic domain slice.
- [ ] Real source admission: missing; existing OG02/OG06 follow-up remains deferred. No source admitted by this work.
- [ ] `resources/release-review.md`: missing; receipt, exact SHA-256, review and any copy destination not applicable yet.
- [ ] `resources/operator-release-approval.md`: missing; receipt, SHA-256 and any copy destination not applicable yet.
- [ ] Real publication/retention/deployment approval and production validation: open.

Provided is separate from validated or admitted. Existing uploads and active
resources/releases are preserved. No credentials belong in this folder.
''')
 state=json.loads((ROOT/'execution/STATE.json').read_text());state['human_responsibilities']=[x for x in state['human_responsibilities'] if x.get('unit_id')!='OG07'];state['human_responsibilities'].append(dict(unit_id='OG07',status='open',path=str((human/'human-responsibility.md').relative_to(ROOT)),checklist_path=str((human/'checklist.md').relative_to(ROOT)),resources_directory=str((human/'resources').relative_to(ROOT)),note='No immediate human action for synthetic domain. Future real source/native admission, publication authority and measured retention/deployment gates remain open.'))
 (ROOT/'execution/STATE.json').write_text(json.dumps(state,indent=2)+'\n')
 cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());dirs=cp.setdefault('human_responsibility_directories',[]);name=str(human.relative_to(ROOT))
 if name not in dirs:dirs.append(name)
 (ROOT/'execution/CHECKPOINT.json').write_text(json.dumps(cp,indent=2)+'\n')
 print(json.dumps(dict(updated=True,go_race_methods=count)))
if __name__=='__main__':main()
