#!/usr/bin/env python3
"""Update W03 owner/checkpoint prose only after successful canonical composition."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from record import NEXT

def main():
 manifest=json.loads((ROOT/'evidence/P13/P13-W03/manifest.json').read_text())
 if manifest['status']!='passed':raise ValueError('Canonical proof required')
 state=json.loads((ROOT/'execution/STATE.json').read_text());ev=state['release_pool_evidence'];reg=json.loads((ROOT/ev['regressions']).read_text());ci=json.loads((ROOT/reg['reports']['ci']).read_text())
 summary='''The P13-W03 unmounted engineering coordinator and standalone public client are
verified: complete warmed graph/tile/search adapter sets; immutable bounded
request chains; explicit old-client windows and safe drain/retirement; current
admission/review-generation checks; bounded public projection; release-aware
conditionals and explicit reload/upgrade errors.

All **20 current browser checks** pass at root and `/maps-service/` in five pinned
projects, with mobile settings explicitly emulated. Actual pinned native G1/G2
engines preserve graph/profile identity across a switch. Seventeen durable
registry inventories, schema checks, real database/process restart, eight pool
race methods and all required database/jobs/metadata/catalogue/permission/control,
CI, 70 fresh foundation-browser, eight lifecycle and five packaging gates pass.
Three current desktop/emulated-mobile rasters were reviewed. The 850 unchanged
product feature-browser checks retain their P12-W05 historical scope.

[Canonical proof](evidence/P13/P13-W03/manifest.json) and the
[OG07 record](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)
retain exact sources, commands/hashes, first failures, selective attempts and the
92 versioned predecessor proofs with exact shared-tooling continuation diffs. No original scenario is marked passed.

Native G1/G2 fixtures use tiny self-authored OSM; coordinator registry/tile/search
and browser style/GeoJSON/route/search adapters are synthetic. Complete native
cross-service/artifact admission, product mounting/identity, distributed retention
and restart reconstruction, full original/source/India/operator/physical-device
and production acceptance remain open. Sources, uploads, user/release state and
active resources remain preserved. No immediate human upload or whole-unit
lessons is due.
'''
 progress=ROOT/'PROGRESS.md';text=progress.read_text();text=text.replace('## Current checkpoint — P13-W01','## Previous checkpoint — P13-W01',1)
 progress.write_text('# Implementation progress\n\n## Current checkpoint — P13-W03 release pools and client pins (22 October 2026)\n\n'+summary+'\n'+NEXT+'\n\n'+text.split('\n',1)[1].lstrip())
 readme=ROOT/'README.md';text=readme.read_text();start=text.index('P13-W01 / OG07');end=text.index('\nImplementation follows',start)
 text=text[:start]+'''P13-W03 / OG07 release-pool/client-pin engineering is verified with actual G1/G2
native chains, durable registry/restart, 20 rendered standalone root/subpath
checks, current required regressions and 70 fresh foundation checks. Native
cross-service/source adapters, product identity/mounting, distributed retention,
full original/device/operator and production acceptance remain open. See
[PROGRESS.md](PROGRESS.md), [the public contract](docs/development/RELEASE-POOLS.md)
and [canonical proof](evidence/P13/P13-W03/manifest.json).
'''+NEXT+'\n'+text[end:];readme.write_text(text)
 p=ROOT/'phased-plan/README.md';text=p.read_text();start=text.index('## Current execution checkpoint');end=text.index('## Previous execution checkpoint',start)
 text=text[:start].replace('Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.',NEXT)+text[start:]
 start=text.index('## Current execution checkpoint');end=text.index('## Previous execution checkpoint',start)
 text=text[:start]+'## Current execution checkpoint — P13-W03 (22 October 2026)\n\n'+summary.replace('](evidence/','](../evidence/').replace('](phased-plan/','](')+'\n'+NEXT+'\n\n'+text[start:end].replace('## Current execution checkpoint','## Previous execution checkpoint',1)+text[end:];p.write_text(text)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';text=p.read_text();anchor='P13-W01 unmounted release-domain engineering is verified with 16 native inventories, actual restart and current required regressions.'
 oldnext='Next safe maps work is P13-W03 / OG07 blue/green graph/tile/search serving pools and client release pinning using exact P13-W01/P09-W01/P06-W06 maps prerequisites. Read owner contracts and prerequisite observations first. P13-W02 remains blocked by P04-W06/source admission. Keep identity/session and further languages/source/corpus follow-up deferred; actual source/operator/physical-device/full original/production gates remain open. No next package is started.'
 text=text.replace(anchor+' '+oldnext,anchor+' P13-W03 unmounted coordinator and standalone-client engineering is verified with actual native graph chains, 20 current rendered root/subpath checks, durable registry/restart and current required regressions. '+NEXT)
 text=text.replace('Read the OG07 owner and exact P13-W01/P09-W01/P06-W06 prerequisite evidence before P13-W03 implementation.','Read the OG07 owner and exact P13-W01/P10-W06/P10-W07 prerequisite evidence before P13-W04 implementation.')
 text=text.replace('Synchronous domain review does not activate P13-W04 operator job/release work.','Synchronous domain review alone does not establish operator job/release acceptance for P13-W04.')
 text=text.replace('**Current checkpoint:** P12-W05','**Previous checkpoint:** P12-W05',1)
 anchor='**Previous checkpoint:** P12-W05'
 index=text.index(anchor)
 text=text[:index]+'**Current checkpoint:** P13-W03 / OG07 coordinator and standalone release-client maps engineering is verified. Twenty rendered root/subpath checks, actual G1/G2 native chains, durable registry/restart and required regressions pass. Complete native cross-service/product/distributed retention and full original/source/operator/device/production acceptance remain open. '+NEXT+'\n\n'+text[index:]
 p.write_text(text)
 owner=ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback'
 p=owner/'plan.md';text=p.read_text().replace('P13-W01 domain engineering verified','P13-W01 domain and P13-W03 coordinator/client engineering verified').replace('P13-W02–W06 have not started.','P13-W02 and W04–W06 have not started.');p.write_text(text)
 p=owner/'checklist.md';text=p.read_text().replace('P13-W01 unmounted domain engineering verified','P13-W01 unmounted domain and P13-W03 coordinator/client engineering verified').replace('- [ ] Pools/client pinning, builds/rebinding, rolling upgrades, retention and full drills in W02–W06.','- [ ] Full native/product pools/client integration, builds/rebinding, rolling upgrades, distributed retention and full drills in W02–W06.')
 section='''## Verified P13-W03 engineering slice

- [x] Read exact prerequisites/common pitfalls and preserve original sources/scenario/resource states.
- [x] All-or-nothing adapter warm, whole-set bounded chains and no fallback.
- [x] Session-window/drain boundaries, cancellation, quotas and revocation/readmission fencing.
- [x] Actual G1/G2 native engine request contexts across publication.
- [x] Seventeen native registry inventories, schema and actual database/process restart.
- [x] Twenty rendered standalone root/subpath browser checks, raw credentials and visual review.
- [x] Current affected regressions, 70 foundation checks, CI, lifecycle and packaging.
- [ ] Actual native tile/search/artifact adapters, main-product client/identity mounting and distributed retention/reconstruction.
- [ ] Full original scenarios, real source/India/operator/physical-device and production acceptance.

'''
 text=text.replace('## Work packages',section+'## Work packages');p.write_text(text)
 p=owner/'validation.md';text=p.read_text().replace('P13-W01 unmounted domain engineering verified','P13-W01 unmounted domain and P13-W03 coordinator/client engineering verified').replace('| P13-W03 | In-flight requests and old browser sessions remain on compatible assets | Not run |','| P13-W03 | In-flight requests and old browser sessions remain on compatible assets | Supporting coordinator/native and 20 rendered standalone checks verified; full original/native cross-service/production acceptance open |');p.write_text(text)
 p=owner/'implementation.md';text=p.read_text().replace('**State:** implementation and verification in progress; no W03 acceptance claim.','**State:** maps engineering slice verified; full original/native cross-service/product/production acceptance remains open.');text+='\n## Verified P13-W03 evidence and remaining boundary\n\n'+summary.replace('](evidence/','](../../../evidence/').replace('](phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/implementation.md)','](implementation.md)')+'\n'+NEXT+'\n\n'+'Reusable commands are in [RELEASE-POOLS.md](../../../docs/development/RELEASE-POOLS.md).\n\n'+''.join('- ['+k+' proof](../../../'+v+').\n' for k,v in ev.items())+'\n';p.write_text(text)
 print(json.dumps(dict(status='updated',ci_evidence=reg['reports']['ci'],ci_keys=list(ci)),indent=2))
if __name__=='__main__':main()
