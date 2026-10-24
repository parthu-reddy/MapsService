#!/usr/bin/env python3
"""Advance checked documentation only after recorded P12-W03 maps verification."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
OWNER=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses'
def main():
 state=json.loads((ROOT/'execution/STATE.json').read_text());w=state['work_packages']['P12-W03']
 if w['maps_implementation']['status']!='verified':raise ValueError('No verified maps slice')
 proof=json.loads((ROOT/w['evidence_path']).read_text())
 if proof['status']!='passed':raise ValueError('Missing canonical proof')
 next_action='Next safe maps work is P12-W04 / OG18 source/layer/style catalogue, candidate previews and release/job domain logic under P10-W06. Privileged publisher/session integration stays deferred. P12-W02 and actual elevation remain source/DEM-gated. Identity and source/corpus/language follow-up stay parked; no next package is started.'
 summary='''The P12-W03 unmounted maps/API slice is verified: ordered SI matrices with
whole-path proof and explicit null states, exact bounded static stop ordering,
source-guarded Dijkstra expansion coverage before isochrone polygons, approximate
trace matching without durable road authority, and immutable synthetic/data-gated
elevation profiles. Five separate capped native workers isolate the analyses
from ordinary routing. A missing DEM remains unavailable.

All 18 native inventories and 120 TLS observations pass, including 5000 trace
points, repeated stops, unreachable and outside-coverage paths, worker stop/restart,
cancellation recovery and separate quotas. The 90-case profile prerequisite,
independent authored reachability/order oracles, 156 current Go race methods,
eight Python foundation tests, fresh native directions, all 70 foundation browser
cells, eight lifecycle and five packaging cases pass. The 740 unchanged feature
browser cells retain their historical scope. No new rendered analysis UI is claimed.

The distinct 25×25 matrix measured 16.4 seconds within the 20-second engineering
deadline; the separate three-second pilot target remains unmet. Real DEM/source/
India admission, product mounting and identity, full original scenarios, physical
devices, distributed/native CPU-preemption capacity and production remain open.
Original sources/scenario outcomes, uploads and active resources/releases are
preserved. No whole-unit lessons or immediate new human upload action is due.
'''
 entry='## Current checkpoint — P12-W03 bounded routing analyses (22 October 2026)\n\n'+summary+'\n[Canonical proof](evidence/P12/P12-W03/manifest.json) and\n[OG17 record](phased-plan/04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/implementation.md)\nretain exact hashes, first failures, scoped retries and predecessor proof versions.\n\n'+next_action+'\n\n'
 p=ROOT/'PROGRESS.md';s=p.read_text();s=s.replace('## Current checkpoint — P12-W01','## Previous checkpoint — P12-W01',1);s=s.replace('# Implementation progress\n\n','# Implementation progress\n\n'+entry,1);p.write_text(s)
 p=ROOT/'README.md';s=p.read_text();a=s.index('**Current priority');b=s.index('\n\nImplementation follows',a);s=s[:a]+'''**Current priority (22 October 2026):** [core maps first; login and sessions at the end](docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md).
P12-W03 / OG17 bounded routing analysis maps/API engineering is verified with
18 native inventories, 120 TLS observations, current CI/native regressions and
70 fresh foundation browser cells. Actual elevation remains DEM-gated and product
routes remain unmounted. The 25×25 fixture meets its 20-second engineering budget;
the three-second pilot target remains open. See [PROGRESS.md](PROGRESS.md) and the
[canonical proof](evidence/P12/P12-W03/manifest.json) for scope and retained failures.
'''+next_action+s[b:];p.write_text(s)
 p=ROOT/'phased-plan/README.md';s=p.read_text();s=s.replace('Next: P12-W03 / OG17 bounded routing analyses; P12-W02 remains source/DEM-gated.','P12-W03 / OG17 bounded analysis maps/API engineering is now verified. Next: P12-W04 / OG18 catalogue/preview/domain work; P12-W02 and actual elevation remain source/DEM-gated.',1);s=s.replace('## Current execution checkpoint — 22 October 2026','## Previous execution checkpoint — P12-W01 (22 October 2026)',1);marker='## Previous execution checkpoint — P12-W01 (22 October 2026)';new='## Current execution checkpoint — P12-W03 (22 October 2026)\n\n'+summary+'\n[Canonical proof](../evidence/P12/P12-W03/manifest.json) and\n[OG17 record](04_MapAndSpatialFeatures/OG17_BoundedRoutingAnalyses/implementation.md)\nretain the exact scope and failures.\n\n'+next_action+'\n\n';s=s.replace(marker,new+marker,1);p.write_text(s)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';s=p.read_text().replace('**Current checkpoint:** P12-W01','**Previous checkpoint:** P12-W01',1);a=s.index('**Previous checkpoint:** P12-W01');new='**Current checkpoint:** P12-W03 / OG17 bounded analysis maps/API engineering is verified.\nEighteen native inventories, 120 TLS observations, the 90-case profile prerequisite,\nindependent oracles, 156 Go race methods, native directions and 70 fresh foundation\ncells pass with current lifecycle/packaging gates. Real elevation remains DEM-gated.\nThe distinct 25×25 matrix took 16.4 s; the 3 s pilot target remains open.\n[Canonical proof](../../evidence/P12/P12-W03/manifest.json) retains first failures\nand versioned predecessors. Full original/source/India/private/device/production\nacceptance remains open. '+next_action+'\n\n';s=s[:a]+new+s[a:];old='P12-W01 / OG24 integrated map workflows and safe view links are verified in their maps scope. Next safe maps work is P12-W03 / OG17 bounded routing analyses under P09-W04.';s=s.replace(old,'P12-W03 / OG17 bounded routing analyses are verified in their maps/API scope. Next safe maps work is P12-W04 / OG18 catalogue, previews and release/job domain logic under the P10-W06 maps prerequisite.');s=s.replace('Read the OG17 owner, contracts and exact P09-W04 maps evidence before its implementation.','Read the OG18 owner, contracts and exact P10-W06 maps evidence before its implementation.');p.write_text(s)
 p=OWNER/'plan.md';s=p.read_text().replace('**Status:** planned; implementation not started.','**Status:** in_progress; maps/API engineering verified, full acceptance open.',1);p.write_text(s)
 p=OWNER/'checklist.md';s=p.read_text().replace('**State:** planned; no application result is claimed.','**State:** maps/API engineering verified; full P12-W03 and original scenario acceptance remain open.',1).replace('- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.','- [x] Read the current folder, contracts, tracker and actual OG01 predecessor lessons; OG14 has no whole-unit lessons.',1);s+='''
## Verified maps/API engineering slice — 22 October 2026

- [x] Strict independently budgeted unmounted matrix/isochrone/match/optimise/elevation APIs.
- [x] Native profile certificate and graph/profile/coverage pins; every non-identity path checked.
- [x] Directed rectangular matrices, repeated indices, null unreachable/unsupported states, 25×25 limit.
- [x] All expanded isochrone edges covered and source guarded; valid polygons and contour ordering.
- [x] Approximate trace matching, 5000 points, timestamps, duplication/outliers/parallel/tunnel/discontinuity handling.
- [x] Exact static occurrence-indexed stop ordering with fixed open/roundtrip endpoints and ten-stop bound.
- [x] Absent DEM unavailable; synthetic immutable raster units/datum/void/direction/bounds verified.
- [x] Eighteen native inventories, 120 TLS observations, independent oracles and required regressions.
- [x] Failures, exact inputs/artifacts, worker cleanup and prior proof versions retained.
- [ ] Three-second pilot matrix target: **unmet; distinct fixture observed 16.4 s**.
- [ ] Real DEM/source/India admission, full original scenarios, product/authentication, devices and production.

The primary full-scenario and package boxes above remain open. Synthetic/API
engineering does not close them. See implementation.md and the canonical manifest.
''';p.write_text(s)
 p=OWNER/'validation.md';s=p.read_text().replace('**Execution status:** not run. All outcomes are expected future assertions.','**Execution status:** maps/API engineering verified in the appended execution record. Full original scenario outcomes remain open; the procedures below are preserved.',1).replace('| Not run |','| Maps/API engineering verified; full acceptance open |',1);s+='''
## Recorded maps/API execution — 22 October 2026

[Canonical P12-W03 proof](../../../evidence/P12/P12-W03/manifest.json) records
18 fresh native inventories, 120 TLS observations, the 90-case profile prerequisite,
independent occurrence-permutation/reachability/unit/sample oracles, 156 Go race
methods, fresh native directions, 70 foundation browser cells, eight lifecycle
and five packaging cases. The 740 unchanged feature browser cells retain their
historical scope. No rendered analysis UI or real-device test is added.

The API contract in `docs/development/ROUTING-ANALYSES.md` freezes units and
bounds. The distinct 25×25 case took 16.4 s, below its 20 s engineering deadline
but above the separate 3 s pilot target. Identity cells explicitly request zero
travel and do not assert road connectivity. Native raster polygons remain
approximate envelopes; selected authored reachability points pass independently.

Actual-source/India/DEM, product/private/session integration, full original
scenario variants and physical-device/production gates remain open. Native
cancellation proof covers connection cancellation/recovered request capacity,
plus a distinct actual worker stop/restart; arbitrary native CPU preemption and
independent map/postal load acceptance are not claimed. Admitted DEM survey/datum
acceptance remains blocked; the tested elevation source is explicitly synthetic.
The full-scenario procedure statuses and source bodies above remain preserved.
''';p.write_text(s)
 p=OWNER/'implementation.md';s=p.read_text().replace('# P12-W03 — Bounded analysis implementation in progress','# P12-W03 — Verified maps/API engineering slice',1).replace('Native\nand regression verification is in progress. No new acceptance or original\nscenario pass is claimed yet; no whole-unit lessons file is due.','Native/API and required regression verification now pass in the scope below.\nFull original scenario acceptance remains open; no whole-unit lessons file is due.');s+='\n## Verified result and current scope\n\n'+summary+'\nThe canonical manifest retains every first native/unit failure, the restricted\nChromium launch failure and the separate permitted retry. It also versions prior\nproofs before advancing their shared dependency closure. Ordinary entry points\nstill perform readiness checks; a bounded analysis session avoids repeated\ncanary queries while preserving graph/source/exact-path checks on every reply.\n\n'+next_action+'\n';p.write_text(s)
 (OWNER/'HumanResponsibility/resources/.gitkeep').touch()
 print('Updated P12-W03 checked maps-only documentation; original full-scenario bodies and outcomes preserved.')
if __name__=='__main__':main()
