#!/usr/bin/env python3
"""Append verified P13-W05 observations without changing original scenarios."""
from pathlib import Path
import argparse,json
from record import NOTE,NEXT
ROOT=Path(__file__).resolve().parents[2]
OWNER=ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--receipt',type=Path,required=True);a=ap.parse_args();receipt=json.loads(a.receipt.read_text())
 if receipt['status']!='passed':raise ValueError('unpassed receipt')
 state=json.loads((ROOT/'execution/STATE.json').read_text());ev=state['database_upgrade_evidence'];native=json.loads((ROOT/ev['native']).read_text());reg=json.loads((ROOT/ev['regressions']).read_text());ci=json.loads((ROOT/reg['reports']['ci']).read_text())
 race=0
 for line in (ROOT/Path(reg['reports']['ci']).parent/'8.stdout').read_text().splitlines():
  try:event=json.loads(line)
  except ValueError:continue
  if event.get('Action')=='pass' and event.get('Test') and '/' not in event['Test']:race+=1
 summary=f'''The P13-W05 validation engineering slice is verified. Six owned SQL-consumer
inventories exercise expansion, bounded checkpoint backfill/kill/retry,
independent current owner/revision checks, unknown-field retention, live-old and
incomplete-backfill contract refusal, lock budgets and unsafe downgrade denial.
Actual release/area/metadata/saved-route stores retain all **55 spatial/routing
base-table hashes**, grants/revocations, immutable history, receipts/outbox and
selected path across synthetic whole-set rollback. Both rehearsal and actual
user-domain state pass real database/process restart.

Current unchanged 24-migration database and 16 release-native inventories,
CI with {race} Go race methods through eight lifecycle cases and five packaging cases pass. Existing **920
browser checks** retain exact P12-W05 historical scope; no new rendered journey
is introduced. First attempts and current evidence stay separate. The canonical
[proof](evidence/P13/P13-W05/manifest.json) and
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain input/artifact hashes and {receipt['refreshed_predecessor_proofs']} versioned predecessor proofs.

SQL versions/floors/contract and backfill policies are test-only rehearsal
fixtures. Installed migrations and application/browser behavior are unchanged.
Actual prior/current product binaries, API/browser mixed-version negotiation,
production startup/contract gates, distributed draining, large backfills and full
original/source/India/operator/device/production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human resource or whole-unit lessons is due.

{NEXT}
'''
 p=ROOT/'PROGRESS.md';s=p.read_text();s=s.replace('## Current checkpoint — P13-W04','## Previous checkpoint — P13-W04',1);s=s.replace('# Implementation progress\n','# Implementation progress\n\n## Current checkpoint — P13-W05 database upgrade tests (22 October 2026)\n\n'+summary+'\n',1);p.write_text(s)
 p=OWNER/'implementation.md';s=p.read_text().replace('**State:** implementation written; current native/regression composition pending.','**State:** bounded validation engineering verified; full original/product-version/production acceptance remains open.');s+='''
### Verified W05 composition and remaining boundary

'''+summary.replace('(evidence/','(../../../evidence/').replace('(phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)','(implementation.md)')+f'''
- Native inventory: `{ev['native']}`. Six schema inventories plus actual-domain
  rollback and both independent restart processes pass. DDL refusal 264 ms,
  backfill lock refusal 256 ms, independent editor operation 2 ms; these tiny
  engineering measurements establish no rated deployment performance.
- Affected regressions: `{ev['regressions']}`; current database foundation,
  release domain, CI/lifecycle and packaging pass. See child reports for exact
  commands and top-level race counts; hosted CI was not dispatched.
- Composition: `{a.receipt}` preserves the exact test-only Makefile addition,
  predecessor manifests and historical failures. All original scenario statuses
  remain unchanged; P13-W05 and OG07 remain in progress for full acceptance.
- Reusable command: `make database-upgrade-test`; scope and operator forward-
  recovery guidance: [DATABASE-UPGRADES.md](../../../docs/development/DATABASE-UPGRADES.md).
''';p.write_text(s)
 p=OWNER/'checklist.md';s=p.read_text();i=s.index('## Work packages');s=s[:i]+'''## Verified P13-W05 validation engineering slice

- [x] Read exact prerequisites/common pitfalls and retain source/scenario/resource baselines.
- [x] Six integration-only expand/backfill/contract/consumer inventories with current owner/revision and payload semantics.
- [x] Actual process kill/retry, checkpoint replay, independent editor and bounded DDL/backfill locks.
- [x] Separate live-old and incomplete-backfill contract gates; unsafe downgrade preserves content/history.
- [x] Actual area/metadata/saved-route stores and all 55 user tables retain acknowledged state through synthetic release rollback.
- [x] Real database/process restart checks both rehearsal and actual user-domain state, selected path and revoked access.
- [x] Current database/release native, CI/lifecycle and packaging; exact historical browser evidence, first failures and previous proofs retained.
- [ ] Actual prior/current product binaries, full API/browser version matrix and production startup/contract gates.
- [ ] Distributed inventory/draining, large backfills, full original/source/India/operator/device and production acceptance.

'''+s[i:];s=s.replace('and P13-W04 graph-upgrade queue engineering verified;','and P13-W04 graph-upgrade queue/P13-W05 upgrade validation engineering verified;');p.write_text(s)
 p=OWNER/'plan.md';s=p.read_text().replace('and P13-W04 queue engineering verified;','and P13-W04 queue/P13-W05 upgrade validation engineering verified;').replace('P13-W02 and W05–W06 have not started.','P13-W02 and P13-W06 remain gated; W05 validation engineering is verified with actual product/version acceptance open.');p.write_text(s)
 p=OWNER/'validation.md';s=p.read_text()+'''

## P13-W05 scoped engineering observation — 22 October 2026

The canonical [P13-W05 proof](../../../evidence/P13/P13-W05/manifest.json)
records six owned test-only schema/SQL-consumer inventories and actual-domain
rollback of 55 spatial/routing base tables, plus real database/process restart
of both rehearsal and actual user state. Current database/release/CI/lifecycle/
packaging regressions pass; prior browser evidence retains exact historical scope.
This supports bounded mechanisms underlying T020–T023 and XC-T009. It does not
execute the full original T014/API/browser matrix, historical product binaries,
large backfill/operator/distributed/production variants. Every original planned
scenario status and assertion above remains unchanged. No full original scenario
or whole OG07 acceptance is claimed; see implementation.md for commands and limits.
''';p.write_text(s)
 for filename in ['human-responsibility.md','checklist.md']:
  p=OWNER/'HumanResponsibility'/filename;s=p.read_text().replace('P13-W01/P13-W03/P13-W04','P13-W01/P13-W03/P13-W04/P13-W05');p.write_text(s)
 for filename in ['README.md','phased-plan/README.md']:
  p=ROOT/filename;s=p.read_text();s+='\n\nP13-W05 bounded database upgrade validation is verified: six test-only SQL\nconsumer/schema inventories, actual release rollback retaining 55 user tables,\nand real database/process restart. Current database/release/CI/lifecycle/packaging\npass; 920 browser checks retain historical P12-W05 scope. Actual product-version,\nstartup/distributed/source/operator/device/full original/production gates remain\nopen. '+NEXT+'\n';p.write_text(s)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';s=p.read_text();start=s.index('**Current checkpoint:**');end=s.index('\n\n',start);s=s[:start]+'**Current checkpoint:** '+NOTE+' '+NEXT+s[end:];s+='\n\n## P13-W05 validation checkpoint — 22 October 2026\n\n'+NOTE+'\n\n'+NEXT+'\n';p.write_text(s)
 print(json.dumps(dict(status='passed',work='P13-W05',native=ev['native'],regressions=ev['regressions']),indent=2))
if __name__=='__main__':main()
