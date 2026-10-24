#!/usr/bin/env python3
"""Update current OG18 navigation after verified domain proof; retain historical text."""
from pathlib import Path
import argparse,json
ROOT=Path(__file__).resolve().parents[2]
NEXT='Next safe maps work is P12-W05 / OG25 client accessibility and compatibility under P12-W01. Preserve the English-only stopping point; further languages/source/corpus follow-up stay parked. Source/DEM, privileged publisher/session, operator deployment, physical devices and production remain open. No next package is started.'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--receipt',type=Path,required=True);a=ap.parse_args();receipt=json.loads(a.receipt.read_text());assert receipt['status']=='passed'
 state=json.loads((ROOT/'execution/STATE.json').read_text());proof=state['catalogue_evidence'];reg=json.loads((ROOT/proof['regressions']).read_text());ci=json.loads((ROOT/reg['reports']['ci']).read_text());index=next(i for i,c in enumerate(ci['commands']) if '-race' in c['argv']);tests=[]
 for line in (ROOT/reg['reports']['ci']).parent.joinpath(str(index)+'.stdout').read_text().splitlines():
  try:d=json.loads(line)
  except ValueError:continue
  if d.get('Action')=='pass' and d.get('Test') and '/' not in d['Test']:tests.append(d['Test'])
 count=len(tests)
 paragraph=f'''The P12-W04 unmounted catalogue/domain slice is verified: immutable safe source,
layer and style bundles; private inventory/preview; separate current publisher
admission; atomic whole-bundle publish/revert and rejection withdrawal; durable
audit/receipts/outbox; and bounded generation-fenced jobs with rebinding review state.

All 15 native inventories and 15 retained/schema-checked TLS observations pass,
including real database/process restart, concurrent publishers, cancellation,
eight-attempt/128-review/32-job limits, current actor revocation/expiry and SQL
isolation. The 22-migration database, permissions/controls, prerequisite road/restart,
{count} current Go race methods, nine Python foundation tests, all 70 fresh foundation
browser cells, eight lifecycle and five packaging cases pass. The 740 unchanged
feature browser cells retain historical scope; no new rendered catalogue UI is claimed.

Real source/India admission, authenticated publisher/product mounting, actual asset
serving/deployment, build/rebinding workers and current road-review verifier integration,
full original scenarios, physical devices and production remain open. Original
sources/scenario outcomes, uploads and active resources/releases are preserved.
No immediate new human action or whole-unit lessons is due.

[Canonical proof](evidence/P12/P12-W04/manifest.json) and
[OG18 record](phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md)
retain exact commands/hashes, source diffs and {receipt['refreshed_predecessor_proofs']} versioned predecessor proofs.

{NEXT}
'''
 p=ROOT/'PROGRESS.md';s=p.read_text().replace('## Current checkpoint — P12-W03','## Previous checkpoint — P12-W03',1);s=s.replace('# Implementation progress\n','# Implementation progress\n\n## Current checkpoint — P12-W04 catalogue and release domain (22 October 2026)\n\n'+paragraph,1);p.write_text(s)
 p=ROOT/'README.md';s=p.read_text();a1=s.index('P12-W03 / OG17');b=s.index('\nImplementation follows',a1);s=s[:a1]+f'''P12-W04 / OG18 catalogue/domain engineering is verified with 15 native inventories,
15 retained/schema-checked TLS observations, database/process restart, current
required regressions and 70 fresh foundation browser cells. Catalogue handlers
remain unmounted; actual source, publisher sessions and operator serving/worker
integration remain open. See [PROGRESS.md](PROGRESS.md) and the
[canonical proof](evidence/P12/P12-W04/manifest.json).
{NEXT}
'''+s[b:];p.write_text(s)
 p=ROOT/'phased-plan/README.md';s=p.read_text();old='Next safe maps work is P12-W04 / OG18 source/layer/style catalogue, candidate previews and release/job domain logic under P10-W06. Privileged publisher/session integration stays deferred. P12-W02 and actual elevation remain source/DEM-gated. Identity and source/corpus/language follow-up stay parked; no next package is started.';s=s.replace(old,NEXT,1);s=s.replace('Next: P12-W04 / OG18 catalogue/preview/domain work;', 'P12-W04 / OG18 catalogue/preview/release/job domain engineering is verified with 15 native inventories, 15 TLS observations/restart and current required regressions. Next: P12-W05 / OG25 client compatibility;',1);s=s.replace('## Current execution checkpoint — P12-W03','## Previous execution checkpoint — P12-W03',1);mark='## Previous execution checkpoint — P12-W03';s=s.replace(mark,'## Current execution checkpoint — P12-W04 (22 October 2026)\n\n'+paragraph.replace('(evidence/','(../evidence/').replace('(phased-plan/','(')+'\n'+mark,1);p.write_text(s)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';s=p.read_text();s=s.replace(old,NEXT,1);old2='P12-W03 / OG17 bounded routing analyses are verified in their maps/API scope. Next safe maps work is P12-W04 / OG18 catalogue, previews and release/job domain logic under the P10-W06 maps prerequisite. P12-W02 remains blocked by P04-W06/source admission and G-DEM-SOURCE. Identity/session and source/corpus/language follow-up stay deferred; no next package is started. Read the OG18 owner, contracts and exact P10-W06 maps evidence before its implementation.';s=s.replace(old2,'P12-W04 / OG18 catalogue, private previews and release/job domain engineering is verified with 15 native inventories, 15 TLS observations, actual restart and current required regressions. '+NEXT+' Read the OG25 owner and exact P12-W01 maps evidence before implementation. P12-W02 and actual elevation remain source/DEM-gated.');p.write_text(s)
 owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration'
 p=owner/'plan.md';s=p.read_text().replace('**Status:** planned; implementation not started.','**Status:** in progress; P12-W04 maps/domain engineering verified; full original/product acceptance open.',1);s=s.replace('## Outcome and ownership','[Verified engineering scope and evidence](implementation.md). Publisher/session and operator serving/worker integration remain deferred; this does not complete OG18.\n\n## Outcome and ownership',1);p.write_text(s)
 p=owner/'checklist.md';s=p.read_text().replace('**State:** planned; no application result is claimed.','**State:** P12-W04 maps/domain engineering verified; full original/authenticated/operator acceptance remains open.',1).replace('- [ ] Read the current folder','- [x] Read the current folder',1);s=s.replace('## Work packages','## Verified maps/domain slice\n\n- [x] Immutable safe bundle codec/schema and private/public inventory/preview.\n- [x] Separate current publisher review; no preview/job/private-source auto-publication.\n- [x] Atomic whole-bundle active pointer/revert, explicit rejection withdrawal and durable audit/receipts/outbox.\n- [x] Capped jobs, eight generations, cancellation/restart/redelivery and bounded opaque rebinding review queue.\n- [x] All 15 native inventories, 15 TLS observations, real restart and current required regressions pass.\n- [x] Original sources/scenario outcomes, historical proofs, uploads and active resources preserved.\n- [ ] Actual source/admission, session/publisher UI, artifact serving and real worker/road-verifier integration.\n\n## Work packages',1);p.write_text(s)
 p=owner/'validation.md';s=p.read_text().replace('**Execution status:** not run. All outcomes are expected future assertions.','**Execution status:** P12-W04 unmounted maps/domain engineering verified; supporting variants are recorded in [implementation.md](implementation.md). Full original procedures and authenticated/operator/source/device/production acceptance remain open. The scenario statuses below retain their original scope.',1);p.write_text(s)
 impl=f'''# OG18 implementation record

## P12-W04 maps/domain engineering — 22 October 2026

**State:** verified in scoped engineering. Full P12-W04/OG18 original and authenticated/operator acceptance remain open.

Read the owning plan/checklist/validation, exact P10-W06 maps evidence and actual
OG22 implementation observations, architecture/contracts, automation rule, maps-first
policy and available OG01 boundary/oracle lessons. OG22 remains open and has no
whole-unit lessons file. Identity, source/corpus and further languages stay deferred.

'''+paragraph.replace('(evidence/','(../../../evidence/').replace('(phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/implementation.md)','(implementation.md)')+f'''
## Evidence and design

- [Native report](../../../{proof['native']}): 15 inventories, 15 actual TLS request/response observations checked against the immutable bundle schema, and actual database/process restart pass. Exact Go/SQL inputs, binaries, images, source hashes, resource caps and first/current runs remain retained.
- [Current regressions](../../../{proof['regressions']}): 22-migration database, current permissions/controls, 22 road inventories/restart, {count} Go race methods/nine Python foundation tests, 70 foundation browser cells, eight lifecycle and five packaging cases pass. No catalogue browser UI was added. Unchanged feature-browser inputs are hash-checked against their historical scope.
- [Acceptance receipt](../../../{a.receipt.as_posix()}): {receipt['refreshed_predecessor_proofs']} exact previous canonical proofs remain versioned. Six earlier-file diffs add the reusable catalogue target and platform schema, advance migration oracles and make the unchanged source-guard policy use four bounded workers with an independent ordered-result parity test; migration bodies 0001–0021 and other domain logic are unchanged.

`platform.layer_catalogue` stores immutable typed descriptors; `maps_spatial` hosts
the unmounted platform adapter. Other service roles have no catalogue privileges.
Publisher review is catalogue-wide authority for current approved MFA publishers,
separate from ordinary per-resource grants. The reviewer cannot approve their own
candidate. Public projection excludes every private/candidate record and all storage
locators. A rejection clears the active pointer, so re-admission cannot silently
reactivate a release. Publication/revert uses one revisioned pointer for the whole
source/style/glyph/sprite set and never edits user resources.

Jobs retain original actor/expiry, stable identity, monotonic checkpoints and bounded
generations. Stale completions and revoked/expired actors fail closed. Completion
creates opaque `review_required` references rather than rebinding roads. A nil trusted
road verifier blocks resolution; the native injected verifier is isolated boundary
evidence only. This does not implement the P13 worker or actual road-review bridge.
The outbox is durable state; external dispatch is unimplemented.

During pre-acceptance review, fixed-array JSON decoding could discard surplus bounds
coordinates and an active rejected candidate could have reappeared on re-admission.
Strict four-coordinate decoding and atomic pointer withdrawal have explicit regression
assertions. The initial native run passed 14 inventories; later passing snapshots add
the attempt/reference boundaries, stricter admission checks and raw/schema-checked TLS
capture. Only the final exact-current run supports this checkpoint. Deliberate denied,
stale, cancelled, quota and injected SQL/outbox-failure assertions are retained as
successful adverse-case evidence, not hidden application failures.

The first shared foundation browser attempt aborted Chromium at sandboxed startup
with SIGABRT and kill EPERM before any cell passed. Its 0-pass/69-skip/one-failure
report remains retained at `evidence/P03/foundation-e2e/20261022T032317.583951Z/report.json`.
The scoped outside-sandbox retry reuses the four exact-current passing native
regressions and has a separate complete 70-cell browser result. This launch failure
is not relabelled a product result or a passing browser run.

The first lifecycle attempt passed seven cases, then its nested CI repository guard
exceeded the fixed 120-second deadline while scanning about 289,566 candidates /
6.36 GB of retained evidence. Its failure remains at
`evidence/P03/lifecycle-commands/20261022T032748.848118Z/report.json` and the nested
CI timeout is retained separately. A complete independent scan then passed with
unchanged rules in 93.919 seconds. The affected lifecycle/CI and packaging gates
have separate fresh passing reports; earlier native/browser results are reused
only with exact-current hashes. Repeated lifecycle CI guard timeouts showed the serial runtime was too close to its fixed deadline. The guard now uses one lstat metadata inspection per file and four workers in bounded batches, retaining the complete candidate set, original serial scanner, every signature/path/size rule, duplicate-path handling and deterministic finding order. The new independent parity case and all nine Python foundation tests pass. The source guard policy and deadline were not weakened.

The next CI attempt reached Go vet/compile and found that two owned baseline
snapshots retained their `.go` suffix. Recursive `./...` treated the evidence as a
second incomplete database package. The failed CI/lifecycle reports remain retained.
The two snapshots were renamed to `.snapshot`, with original bytes/hash verification
and a separate relocation receipt. No application behavior was changed to fix this
evidence-layout mistake. Fresh lifecycle/CI and packaging then pass.

See [reusable commands and adopted bounds](../../../docs/development/LAYER-CATALOGUE.md)
and [human responsibilities](HumanResponsibility/human-responsibility.md). No immediate
new human action, source upload or whole-unit lessons file is due.
'''
 (owner/'implementation.md').write_text(impl)
 print(json.dumps(dict(updated=True,go_race_methods=count,scope='Maps/domain only; original scenario outcomes preserved'),indent=2))
if __name__=='__main__':main()
