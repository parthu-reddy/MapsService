#!/usr/bin/env python3
"""Update verified W04 tracking prose without changing original scenario outcomes."""
from pathlib import Path
import argparse,json
from record import NOTE,NEXT
ROOT=Path(__file__).resolve().parents[2]
OWNER=ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--receipt',type=Path,required=True);a=ap.parse_args();receipt=json.loads(a.receipt.read_text());assert receipt['status']=='passed'
 state=json.loads((ROOT/'execution/STATE.json').read_text());proof=state['rebinding_evidence'];reg=json.loads((ROOT/proof['regressions']).read_text());ci=json.loads((ROOT/reg['reports']['ci']).read_text());index=next(i for i,c in enumerate(ci['commands']) if '-race' in c['argv']);count=0
 for line in (ROOT/reg['reports']['ci']).parent.joinpath(str(index)+'.stdout').read_text().splitlines():
  try:d=json.loads(line)
  except ValueError:continue
  if isinstance(d,dict) and d.get('Action')=='pass' and d.get('Test') and '/' not in d['Test']:count+=1
 paragraph=f'''P13-W04 unmounted graph-upgrade queue engineering is verified. Jobs pin both
release review generations and trusted catalogue/profile bridges. Explicit road
split/merge/quarantine decisions commit with the queue, audit, receipts and
outbox. Current authority, source revisions, generation/delegation limits and
revoked-input cancellation are enforced. Stored saved paths stay immutable;
control approvals never migrate to G2.

All **16 native inventories**, independent schema checks and actual database/
process restart pass. The 24-migration database and required release/road/saved/
typed-control/jobs/metadata/catalogue/permission/control gates, {count} top-level
Go race methods in current CI, 70 fresh foundation-browser checks, eight lifecycle
and five packaging cases pass. The 850 unchanged feature-browser checks retain
P12-W05 historical scope; no rendered queue/product review journey is claimed.

[Canonical proof](evidence/P13/P13-W04/manifest.json) and
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain commands/hashes, first failures, selective attempts and
{receipt['refreshed_predecessor_proofs']} versioned predecessor proofs with exact shared-file diffs.
[Reusable commands](docs/development/GRAPH-UPGRADE-REVIEWS.md) retain the contract.

Release payloads, straight-edge catalogues and route observations are synthetic.
Actual native source/catalogue adapters and retirement/replay, rendered product
identity/review, distributed workers/catalogue verifier/retention, all original
scenarios, source/India/operator/device and production acceptance remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No immediate human upload or whole-unit lessons is due.

{NEXT}
'''
 p=ROOT/'PROGRESS.md';s=p.read_text().replace('## Current checkpoint — P13-W03','## Previous checkpoint — P13-W03',1);s=s.replace('# Implementation progress\n','# Implementation progress\n\n## Current checkpoint — P13-W04 graph-upgrade reviews (22 October 2026)\n\n'+paragraph,1);p.write_text(s)
 p=ROOT/'README.md';s=p.read_text();start=s.index('P13-W03 / OG07');end=s.index('\nImplementation follows',start);s=s[:start]+'''P13-W04 / OG07 graph-upgrade queue engineering is verified with sixteen native
inventories/schema/restart, current required regressions and seventy fresh
foundation-browser checks. Actual native source/catalogue adapters, product
identity/review UI, distributed workers/retention and full original/production
acceptance remain open. See [PROGRESS.md](PROGRESS.md),
[the contract](docs/development/GRAPH-UPGRADE-REVIEWS.md) and
[canonical proof](evidence/P13/P13-W04/manifest.json).
'''+NEXT+'\n'+s[end:];p.write_text(s)
 p=ROOT/'phased-plan/README.md';s=p.read_text().replace('Next: P13-W03 serving pools/client pinning;','P13-W03 pool/client engineering and P13-W04 graph-upgrade queue engineering are verified in scope. Next: P13-W05 rolling schema/application upgrade tests;',1);s=s.replace('## Current execution checkpoint — P13-W03','## Previous execution checkpoint — P13-W03',1);idx=s.index('## Previous execution checkpoint — P13-W03');s=s[:idx]+'## Current execution checkpoint — P13-W04 (22 October 2026)\n\n'+paragraph.replace('(evidence/','(../evidence/').replace('(phased-plan/','(').replace('(docs/','(../docs/')+'\n'+s[idx:];p.write_text(s)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';s=p.read_text();start=s.index('**Current checkpoint:**');end=s.index('\n\n',start);s=s[:start]+'**Current checkpoint:** '+NOTE+' '+NEXT+s[end:];old=json.loads((ROOT/receipt['baseline']/'inputs/execution/CHECKPOINT.json').read_text())['next_safe_action'];s=s.replace(old,NEXT);s=s.replace('Read the OG07 owner and exact P13-W01/P10-W06/P10-W07 prerequisite evidence before P13-W04 implementation.','Read the OG07 owner and exact P13-W01/P03-W04 prerequisite evidence before P13-W05 implementation.');p.write_text(s)
 p=OWNER/'plan.md';s=p.read_text().replace('P13-W01 domain and P13-W03 coordinator/client engineering verified','P13-W01 domain, P13-W03 coordinator/client and P13-W04 queue engineering verified',1).replace('P13-W02 and W04–W06 have not started.','P13-W02 and W05–W06 have not started.',1);p.write_text(s)
 p=OWNER/'checklist.md';s=p.read_text().replace('P13-W03 coordinator/client engineering verified','P13-W03 coordinator/client and P13-W04 graph-upgrade queue engineering verified',1).replace('## Work packages','''## Verified P13-W04 engineering slice

- [x] Read exact release/correction/control prerequisites and common pitfalls.
- [x] Capture pinned private bounded queues with owner seek pagination.
- [x] Hold current release admissions through atomic road/queue/audit commits.
- [x] Explicit split/merge/quarantine reviews; stale source heads cannot overwrite edits.
- [x] Immutable saved-path history and non-migrated control approvals; availability explicit.
- [x] Generation/delegation/quota/cancellation boundaries and current per-subject ACLs.
- [x] Sixteen native inventories/schema and actual database/process restart.
- [x] Required current regressions/CI, seventy foundation browser checks and proof preservation.
- [ ] Actual native catalogue/retirement/replay and source admission adapters.
- [ ] Product identity/rendered reviews, distributed workers/catalogue verifier/retention and full original acceptance.

## Work packages''',1);p.write_text(s)
 p=OWNER/'validation.md';s=p.read_text().replace('P13-W03 coordinator/client engineering verified','P13-W03 coordinator/client and P13-W04 queue engineering verified',1).replace('| P13-W04 | Changed geometry does not silently move metadata; record availability explicit | Not run |','| P13-W04 | Changed geometry does not silently move metadata; record availability explicit | Supporting sixteen-inventory queue/domain/schema/restart proof verified; full original/native/product acceptance open |',1);p.write_text(s)
 p=OWNER/'implementation.md';s=p.read_text().replace('**State:** 16 current native inventories, independent schema and database/process\nrestart verified; required regressions and canonical composition in progress.','**State:** unmounted queue engineering verified; full original/native/product/production acceptance remains open.',1);s+='\n### Verified W04 composition and remaining boundary\n\n'+paragraph.replace('(evidence/','(../../../evidence/').replace('(docs/','(../../../docs/').replace('(phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)','(implementation.md)')+f'''\n- Native/schema/restart: `{proof['native']}`.
- Current required regressions and CI: `{proof['regressions']}`.
- Composition receipt: `{a.receipt.resolve().relative_to(ROOT)}`.
- Final integrity report is linked by `execution/STATE.json` and `CHECKPOINT.json`.

Historical reports above retain their original scope and pending-at-that-time
wording. This verified composition supersedes their pending state without erasing
any failed attempt. No full original scenario or whole-unit completion is claimed.
''';p.write_text(s)
 p=OWNER/'HumanResponsibility/checklist.md';s=p.read_text().replace('verified P13-W01 synthetic domain slice','verified P13-W01/P13-W03/P13-W04 engineering slices',1);p.write_text(s)
 p=OWNER/'HumanResponsibility/human-responsibility.md';s=p.read_text().replace('No immediate upload or operator action is needed for P13-W01 synthetic engineering.','No immediate upload or operator action is needed for P13-W01/P13-W03/P13-W04 bounded engineering.',1);p.write_text(s)
if __name__=='__main__':main()
