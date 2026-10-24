#!/usr/bin/env python3
"""Update owning execution prose after the verified W05 receipt exists."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
def main():
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
 assert state['work_packages']['P09-W05']['maps_implementation']['status']=='verified'
 assert cp['current_task_id']=='P11-W04'
 count=state['application_service_tests_executed'];reports=state['routing_directions_evidence'];native=json.loads((ROOT/reports['routes']).read_text())
 summary=f'''P09-W05 has a verified inactive directions maps slice: 80 fresh root/subpath
browser cells cover native alternative selection, matching path/metrics/instructions,
ordered/repeated waypoint editing, map picking, explicit truck/static/dismount
states, cancellation/stale responses and style/retry reconstruction. Three native
inventories, all 90 prerequisite legality cases and {native['native_observations']} first-party HTTP/schema
observations pass. Current affected regressions pass: 120 map, 80 postal explorer
and 70 foundation browser cells, {count} ordinary Go race methods, eight lifecycle
and five packaging cases. The retained root map pass was hash-verified with only the exact final screenshot timeout change; the subpath map inventory reran. [Canonical W05 proof](evidence/P09/P09-W05/manifest.json)
and [OG14 implementation](phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)
retain commands/hashes, first failures, source snapshots and the mobile capture
limitation. Full original/P06/save-reload/source/physical-device/production gates
stay open; unverifiable short reverse paths are explicitly refused. P09-W06 waits
on P04-W06/source admission. Independent P11-W03 maps/API work is already verified. Next is P11-W04 reviewed multilingual/typo/address relevance corpus;
source follow-up stays parked and identity remains deferred.\n'''
 p=ROOT/'PROGRESS.md';s=p.read_text();s=s.replace('# Implementation progress\n','# Implementation progress\n\n## Maps work — P09-W05 directions UI (21 October 2026)\n\n'+summary,1)
 s=s.replace('**Next safe action: P09-W05 / OG14 — route panel, alternatives, instructions, ordered waypoint editing and cancellation/stale-response protection.**','**Next safe action: P11-W04 / OG15 — reviewed multilingual, typo and address relevance corpus.**')
 s=s.replace('No new browser result or source follow-up is claimed. Next is P09-W05 route UI.','The W04 run remains native/API evidence; the new W05 rendered maps slice is recorded above. Source follow-up remains parked.')
 p.write_text(s)
 p=ROOT/'phased-plan/README.md';s=p.read_text();s=s.replace('Next: P09-W05 / OG14 route panel, alternatives, instructions, waypoints and cancellation/stale-response protection.','Next: P11-W04 / OG15 reviewed multilingual, typo and address relevance corpus.')
 block=summary.replace('(evidence/','(../evidence/').replace('(phased-plan/','(')
 s=s.replace('## Current execution checkpoint — 20 October 2026\n','## Current execution checkpoint — 20 October 2026\n\n'+block,1)
 s=s.replace('No new browser result or source follow-up is claimed. Next is P09-W05 route UI.','The W04 run remains native/API evidence; W05 rendered work is recorded above. Source follow-up stays parked.')
 s=s.replace('Next is P09-W05 / OG14 under','Next is P11-W04 / OG15 under').replace('P09-W05 / OG14 route UI validation under','P11-W04 / OG15 reviewed relevance corpus work under')
 s=s.replace('## Current execution checkpoint — 20 October 2026','## Current execution checkpoint — 21 October 2026',1)
 s=s.replace('98 top-level Go tests',str(count)+' top-level Go tests');p.write_text(s)
 p=ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md';s=p.read_text();s=s.replace('**Current work:** P09-W05 / OG14 route panel, alternatives, instructions, waypoints and cancellation/stale-response protection.','**Current work:** P11-W04 / OG15 reviewed multilingual, typo and address relevance corpus.\n\n'+summary.replace('(evidence/','(../../evidence/').replace('(phased-plan/','(../../phased-plan/'))
 s=s.replace('No new browser result or source follow-up is claimed. Next is P09-W05 route UI.','The W04 run remains native/API evidence; W05 rendered work is recorded above. Source follow-up stays parked.')
 old='''Continue P09-W03 / OG14 bounded
input, snapped-point and full-path coverage/no-route work on tiny owned fixtures,
following row-2 postal/routing/search priority before areas. W05 actual
India review waits on P04-W06/source admission, and source follow-up stays parked.'''
 new='''Routing graph, adapter, coverage, profile and directions maps slices are
verified. Independent P11-W03 search coverage/language/source work is also verified.
Continue P11-W04 / OG15 reviewed multilingual, typo and address relevance corpus,
following row-2 postal/routing/search priority before areas. P09-W06 actual India
route review waits on P04-W06/source admission; source follow-up stays parked.'''
 assert old in s;s=s.replace(old,new)
 p.write_text(s)
 owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections'
 p=owner/'plan.md';s=p.read_text().replace('P09-W04 four-profile maps slice verified; full acceptance remains open.','P09-W04 four-profile and P09-W05 directions maps slices verified; full acceptance remains open.');p.write_text(s)
 p=owner/'checklist.md';s=p.read_text().replace('P09-W04 four-profile maps slice verified.','P09-W04 four-profile and P09-W05 directions maps slices verified.')
 old='''- [ ] **P09-W05 — Build route panel, alternatives, instructions, waypoint editing and cancellation**
  - [ ] Acceptance: Selected path/instructions correspond; stale requests cannot replace a newer result.
  - [ ] Retain actual invocation, versions, observed results and evidence.'''
 new=f'''- [ ] **P09-W05 — Build route panel, alternatives, instructions, waypoint editing and cancellation**
  - [x] Maps slice: native legal alternatives keep selected geometry/directed walk/metrics/narrative together; ordered/repeated stops, map picking, truck/static/dismount states, real API/native-proxy cancellation and stale-response guards pass 80 fresh root/subpath browser cells.
  - [x] Three native inventories, 90 legality cases, {native['native_observations']} first-party HTTP/schema responses, 120 map / 80 postal / 70 foundation rendered regressions, {count} ordinary Go race methods, eight lifecycle and five packaging cases pass. [Canonical proof](../../../evidence/P09/P09-W05/manifest.json) and [implementation](implementation.md) retain exact commands/hashes/first failures.
  - [ ] Full acceptance: original P06-W04/scenario obligations, selected-path save/reload under P10-W04/deferred identity, actual sources/India corpus/physical devices and production remain open. Some short reverse native edge walks cannot be verified and are explicitly refused.'''
 assert old in s;s=s.replace(old,new);p.write_text(s)
 p=owner/'validation.md';s=p.read_text().replace('| P09-W05 | Selected path/instructions correspond; stale requests cannot replace a newer result | Not run |','| P09-W05 | Selected path/instructions correspond; stale requests cannot replace a newer result | Maps slice verified: 80 fresh route cells plus current native/map/postal/foundation/CI regressions; full original/source/save-reload acceptance stays open |')
 s+='''\n## Current W05 supporting execution\n\nThe [canonical maps-slice proof](../../../evidence/P09/P09-W05/manifest.json)
records actual native alternative/directed-path, ordered-stop, instruction/metrics,
strict input/profile, cancellation/stale response and reconstruction checks. All
five pinned browser/emulated-device projects ran at root and subpath with retries
off. P09-T018/T019/T020/T021/T022/T023/T028 have this scoped supporting evidence;
original full scenario statuses above remain planned, including saved selection
reload and full P06/source/profile/actual-India obligations. This does not close
an original scenario or whole OG14. Physical devices and full accessibility remain
separate. The original tall mobile DPR capture artifact is retained; clean
viewport/CSS-scale capture and a single unchanged app/header/workspace DOM support
visual review. See implementation.md for exact first failures and limits.\n''';p.write_text(s)
 p=owner/'implementation.md';s=p.read_text();s+='''\n## W05 verified maps slice and current continuation\n\n'''+summary.replace('(evidence/','(../../../evidence/').replace('(phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections/implementation.md)','(implementation.md)')
 s+='\nActual accepted reports:\n\n'+''.join('- ['+n+'](../../../'+rel+')\n' for n,rel in reports.items())
 s+='''\nThe frozen 53,519-byte owned graph was reused only after current source/profile/
OSM-config/engine/file verification and copying into a separate runtime. All 90
legality cases and the current native/API/browser inventory reran; no previous
browser pass was substituted. Current Go/TypeScript snapshots, raw native
requests/responses/timings, binaries, browser revisions, traces/screenshots and
failed attempts remain hash-bound. Existing independent-client proof passed exact
current-input/artifact verification and retains its original scope; its example
client imports no application workspace/API.\n\nThe native proxy delay first failed to observe disconnect because it had not
consumed the body. It now holds only the actual alternatives RPC after draining
that body, and every browser cancellation must increase both independent API and
native-proxy counters before a fresh route succeeds. The native raw collector is
bounded to 64 MiB and writes after timed work. Three earlier corpus cases failed
closed under native availability deadlines; fixture disk work was a possible
contributor, not a proven cause. No application/engine deadline was relaxed.\n\nOther retained development findings include component/model module-name casing,
Node ESM test resolution, wrong coordinate wire names, an unsuitable alternative
fixture and truck clearance assumption, short reverse trace collapse, sandbox
launch and internal-network loopback failures, asynchronous audit response races,
journey/capture harness budgets, an option-disabled assertion mismatch, and a
completed non-navigation Add stop click stalled in the driver's navigation wait.
That repeated click now has explicit per-action stop-count and unchanged-URL
assertions. An empty panel defers route GeoJSON setup until a result exists.
Malformed response shapes have one bounded friendly failure state.\n\nA separate rendered mobile inspection found one app/header/workspace before and
after capture, no page errors/overflow, and clean viewport/CSS-scale images. One
original tall native-DPR full-page image repeats content and is excluded from
positive layout evidence; its exact raster/capture cause remains unconfirmed.
The separate inspection adds no E2E acceptance count or physical-device proof.\n\nNo whole-unit lessons file is due. Full W05/OG14/original scenario/source/rights/
India corpus, selected-route persistence/reload, exact fractional binding/matching,
physical-device, capacity and production acceptance remain open. Source follow-up
stays parked; no new human input or active release was requested/created.\n''';p.write_text(s)
 print(json.dumps(dict(status='passed',next=cp['current_task_id'],go_methods=count)))
if __name__=='__main__':main()
