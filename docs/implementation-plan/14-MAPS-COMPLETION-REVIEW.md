# Maps core completion review — 23 October 2026

**Decision: maps implementation remains unfinished. Identity and sessions stay
deferred.** This is the completion review requested by the P13-W05 checkpoint;
it does not close the maps stage or any original work-package/scenario gate.

The review covers all **46** work packages in `maps_first_execution.maps_core`.
The authored [package assessment](maps-core-review.v1.json) names each owner,
remaining maps work and current source basis. The retained
[full review](../../evidence/planning/maps-core-review/20261023T011340.800422Z/audit-2/report.md)
and [machine report](../../evidence/planning/maps-core-review/20261023T011340.800422Z/audit-2/report.json)
record original and maps prerequisites, current canonical proof hashes and exact
source/owner inputs. Hash integrity is checked again; product/native/browser
acceptance is retained within its recorded historical scope.

## Independent implementation remains

1. **P10-W02 / OG20: trusted native road catalogue and fraction bridge.**
   `roads.Edge.Geometry` currently contains two points and `pointAt` interpolates
   a straight segment. `InspectProfilePath` returns directed edge IDs and shape
   indices and explicitly makes no fractional/durable binding claim. Neither
   independently proves the missing curved native-edge mapping. This is the
   selected next slice, using the exact verified P10-W01, P02-W05 and P09-W04
   maps prerequisites. No new dependency override or dataset is needed for a
   tiny owned native engineering fixture.
2. **Road selection, live route saving and native enrichment.** P10-W02 still
   needs rendered explicit selection. P10-W04/P12-W01 have immutable store
   snapshots and a panel that loads by reference, but `RoutePanel` has no save
   action. Native accepted route/catalogue context must reach durable creation,
   recalculation and annotations before their rendered save/reload journey can
   pass. P10-W05/W06 must consume that exact context; domain matching and review
   already exist and must not be reimplemented. Saved-route timestamp validation
   also needs a focused CP-016 review: it still compares `time.Location` identity.
3. **Typed controls and administration adapters.** P10-W07 has actual native
   compiled-policy fixture proof, but general catalogue/legality import and
   service/route/cache composition remain unfinished. P12-W04 has catalogue,
   preview and job state, but real artifact serving, build workers and the road
   review verifier still need integration. Privileged product/session UI remains
   deferred under the existing policy.
4. **Public serving and releases.** P09-W02 has an actual native candidate handler;
   default `maps-routing` still mounts the explicit unavailable handler. Native
   release component decoders, complete tile/search adapters and main public
   client release wiring remain open in P13-W01/W03. P13-W04 still needs native
   catalogue/verifier and retirement/replay integration. P13-W05's schema consumers
   are test-only rehearsals; actual product startup/contract/version gates and the
   API/browser old/new matrix remain unfinished. Distributed retention/draining,
   large backfills and production capacity also remain unaccepted. P06-W04's
   complete canonical public details/stable source references and P12-W03's
   release-backed serving and unmet three-second matrix target stay explicit.

These are implementation and integration gaps. They are not all blocked by
actual India data or by deferred identity. The selected road bridge establishes
an upstream contract needed by several later gaps; it does not authorize all
follow-ups at once. Re-read the common pitfalls, owner documents and exact
current dependencies before each slice, then run its affected checks.

## Gates and retained scope

Five packages remain unexecuted: P07-W05, P09-W06, P12-W02 and P13-W02 retain
their P04-W06/source prerequisites; P13-W06 depends on P13-W02/W03/W04/W05.
P04-W06 still depends on P01-W05 and the postal/coverage/rights gates. Terrain
also requires G-DEM-SOURCE; its honest unavailable state is not terrain
implementation. This review grants no new exception to those dependencies.

English search engineering stays at its accepted scope. Actual-source judged
corpus, further languages and source acquisition remain parked. Device and
assistive-technology limitations, original authenticated scenarios, operator
deployment and production acceptance remain open. Existing human-responsibility
files retain these actions; this review requests no new upload or provisioning.

Later evidence resolves some old owner notes: W03 implemented metadata lifecycle,
W04 implemented saved-path persistence, W05 implemented permitted enrichment,
W06 implemented corrections/transfer and P13-W04 implemented bounded review
queues. They are not missing domain implementations merely because an earlier
checkpoint lists them. Their native/product adapters and complete acceptance
remain separate. The OG07 P13-W05 summary row is corrected from stale “Not run”
to its verified supporting scope; original scenario procedures remain unchanged.

## Repeatable review and preservation

```sh
python3 scripts/implementation/review_maps_core.py \
  --baseline evidence/planning/maps-core-review/20261023T011340.800422Z \
  --output evidence/planning/maps-core-review/20261023T011340.800422Z/audit-2
python3 -m unittest discover -s tests/contract -p test_maps_core_review.py -v
```

Use a new output path on subsequent audits; attempts are immutable. The auditor
checks every maps row exactly once, refuses unsupported completion/identity
claims, checks the selected original/maps dependency list, verifies every
currently accepted/scoped canonical proof and compares original scenarios,
work-package records, dependencies, active resources/releases, source documents,
application source, uploaded resources and the separate supplement to baseline.
An audit failure is retained separately and does not change a product result.
The script checks declared evidence integrity and authored review coverage; it
does not automatically prove semantic implementation completeness.

Applicable prevention rules: **CP-002, CP-005, CP-006, CP-007, CP-009 and CP-016**.
Only scheduling/review records and reusable audit tooling change. Canonical
product proofs and application code remain unchanged, so this review requires
plan/contracts/execution/evidence validation rather than repeated browser flows.
No owning unit is complete and no whole-unit lessons file is created.

The first full audit retained zero input/artifact digest mismatches across 150
canonical proofs, but rejected 20 legacy scenarios for a missing optional copied
input map. Their actual schema stores evidence path/run ID without that map.
The corrected auditor requires the work-package mirror and validates any scenario
mirror when present; all canonical input/artifact digests remain mandatory.
The [first attempt](../../evidence/planning/maps-core-review/20261023T011340.800422Z/audit/report.json)
is preserved separately from the corrected complete audit. A regression checks
both legacy-scenario acceptance and mismatched/missing required mirror refusal.

Final plan/contracts/execution/repository/doctor and six audit-regression results
are composed in the [final receipt](../../evidence/planning/maps-core-review/20261023T011340.800422Z/validation-final/report.json).
The first planning attempt ran before the linked audit Markdown existed and is
retained as failed. Only affected coverage/plan validation is retried after that
artifact exists. The receipt preserves exact before/after review-reference and
pitfall/document changes; all canonical proofs and application source remain
unchanged. The complete audit retains its earlier metadata snapshot and scope.
