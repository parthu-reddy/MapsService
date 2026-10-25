# Four small MapsService jobs — batch 2

Prepared: 24 October 2026. These are test-patch preparation jobs for review.
Target effort: about 5–10 minutes per job; this is an estimate, not measured runtime.

## Prompt for the receiving agent

Work in `/Users/parthureddy/Documents/MapsService.nosync`. Complete J01–J04 below
sequentially. Save your findings after each job. Do not spawn agents or create
chats. If a job becomes unclear, report the uncertainty and continue with the
independent jobs. The primary agent will review your proposed patches, integrate
approved changes, run the applicable checks and record any acceptance updates.

Write your complete output to this ONE file, creating it if absent:

`/Users/parthureddy/Documents/MapsService.nosync/docs/development/agent-handoffs/2026-10-24-small-jobs-batch-2/RESULTS.md`

Only create/edit that output file in the repository. Leave this TASKS.md unchanged.
Prepare proposed diffs in RESULTS.md; do not apply them to source files. Scratch
files in `/private/tmp` are allowed. Preserve any existing results; append a new
dated attempt if the output already exists.

Do not edit application code, tests, plans, trackers, evidence, originals or other
agents' work. Do not stage/commit, install tools, start services/Docker/browsers,
clean caches, or run runtime/regression suites. Read-only searches, file reads,
hashing and `git apply --check` against scratch patch files are enough. A successful
patch dry run is not a passing test. Label prepared patches `PREPARED_UNTESTED`.

## Context and required reading

This is a fresh batch. The earlier `2026-10-24-small-jobs` batch has already been
reviewed/integrated; do not repeat its metadata-page assertions, template-error
assertion or guide review. Routing-template HTTP/UI support has since progressed;
do not restore older template-unavailability behavior.

Read repository `AGENTS.md`, the current checkpoint at the top of `PROGRESS.md`,
the mandatory preflight in `docs/testing/AUTOMATION.md`, and the common-pitfalls
index with relevant CP-001/002/006/014/018 entries. CP-001 requires valid non-target
constraints; CP-002 requires independent expected values; CP-006 requires exact
source hashes and honest historical/current scope; CP-014 preserves original
responses and independent capture failures; CP-018 requires coverage review/reuse.

J01/J02 belong to P10-W02 / OG20; J03/J04 support P10-W03 / OG19. Read the owning
plan, checklist, validation and relevant actual implementation/preflight sections:

- `phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/`
- `phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/`

Consult the exact dependencies in `docs/implementation-plan/PLAN-TRACKER.json` and
their relevant actual observations before proposing assertions. P10-W02 depends on
P10-W01/P02-W05/P09-W04; P10-W03 depends on P10-W01/P06-W04. The OG20 implementation
record's rendered-selection and coverage/reuse sections, OG19's response-capture
section, and OG01's completed boundary/oracle lessons are the relevant starting
references. Open prerequisite units have no completion-only lessons yet. These
preparation jobs do not advance a work package or activate supplemental features.

## J01 — Road-list page boundaries and identity validation

Proposed destination: `tests/roads/client.test.mjs`.
Read `apps/web/src/roads/client.ts` (`roadPage`), the complete existing road client
tests, relevant road-list assertions in `tests/e2e/roads/selection.spec.ts`, and
`docs/development/ROAD-SELECTION.md` (20-item permission-filtered page contract).

At handoff creation, the road client test did not import or directly test
`roadPage`. Confirm that remains true. Prepare ONE small test for this distinct
client response-validation contract; do not append it to the unrelated snapshot
hash or curved-geometry tests. Record why a separate test is appropriate.

Reuse the existing `test`, `assert` and valid fixture `id`. Add `roadPage` to the
existing client import. Build otherwise-valid items with distinct valid UUIDs,
nonempty label `Road`, and a fixed UUID prefix plus a zero-padded 12-digit counter.
Propose these assertions:

- Accept 0, 19 and 20 items, checking the exact returned item count.
- Reject 21 distinct valid items with `/Road list is invalid/`.
- Reject two identical IDs in a two-item page with valid labels.
- Accept a valid `next_after: id` and preserve it exactly.
- Reject `next_after: 'not-a-uuid'` on an otherwise-valid one-item page.

Count, duplicate and cursor cases must be separate inputs. Keep all existing tests
unchanged. Aim for at most 16 added lines, excluding the import change. If current
coverage already contains an assertion, cite it and omit the duplicate proposal.

## J02 — Road-label UTF-8 byte boundary

Same proposed destination and SAME new `roadPage` test as J01. Read the label
validation in `apps/web/src/roads/client.ts` and `internal/roads/store.go`
(`CreateRoad`, 256-byte label bound). This job concerns byte length only.

Using one valid item with the existing UUID and no cursor, propose acceptance of
`'é'.repeat(128)` and rejection of `'é'.repeat(128) + 'a'`. The literal `é` must be
U+00E9, not a decomposed sequence. Independently assert their UTF-8 sizes are 256
and 257 bytes with the existing global `TextEncoder`. For the accepted page,
check the label remains exactly the supplied string. Use the same explicit error
message matcher as J01. No new test, helper file, dependency or application change.
Aim for at most 6 additional lines. Combine J01/J02 into one cumulative patch for
the client test file, against one recorded source version.

## J03 — Capture succeeds at the exact 2 MiB limit

Proposed destination: `tests/roads/response-capture.test.mjs`.
Read this entire test file and `tests/e2e/roads/response-capture.ts`.

The existing fault test rejects a body of 2 MiB plus one byte; the streamed success
test covers a much smaller body. Extend the EXISTING streamed success test with
an independent local fixture at its end. Do not shift the fault test's `rows[0]`,
`rows[1]`, `rows[2]` assumptions or change its existing overflow assertion.

Construct a valid JSON string body with exactly 2,097,152 ASCII bytes: two quote
characters around `'x'.repeat(2097150)`. Use a new `Response`, the existing `setup`
helper and a separate local rows array. Require exactly one captured row; exact
raw text; `bytes === 2097152`; no `failure`; the same original Response returned;
one underlying request; its original body still readable and exactly equal; and
an empty pending-capture set after completion. Keep the existing stream/Unicode/
precision and failure assertions unchanged. Aim for at most 12 added lines.

No browser test or recorder implementation change is requested. This verifies
the observer's inclusive byte limit, not an application response-size policy.

## J04 — Exact capture-completeness counters

Same proposed destination as J03. Extend the EXISTING recorder fault/completeness
test, reusing `captureCompleteness`. Preserve every earlier assertion. Add these
three small, independent cases with `assert.deepEqual` and literal expected
objects. The tuple columns below map directly to the result field names.

| Input | complete | protocol_responses | captured_responses | missing | unexpected | failures |
| --- | --- | --- | --- | --- | --- | --- |
| Protocol `[{key:'same'}]`; copies `[{key:'same'}]` with no raw body and no failure field | false | 1 | 1 | 0 | 0 | 1 |
| Protocol `[{key:'same'}]`; two copies, each `{key:'same',raw_body:'{}'}` | false | 1 | 2 | 0 | 1 | 0 |
| Protocol `[{key:'same'}]`; copies `[{key:'same',raw_body:''}]` | true | 1 | 1 | 0 | 0 | 0 |

These distinguish a missing body from a missing inventory row, an extra duplicate
from a missing duplicate, and a captured empty body from an absent body. Empty raw
text is a capture result; this helper does not validate JSON. Do not copy the
implementation's counting algorithm to generate expectations. Aim for at most
6 added lines. Combine J03/J04 into one cumulative patch for the recorder test.

## Required RESULTS.md format

Keep the report concise. Include these headings:

1. `Summary`: J01–J04, each with status `PREPARED_UNTESTED`, `ALREADY_COVERED`,
   `SOURCE_CHANGED` or `NEEDS_OWNER_DECISION`, plus one sentence describing it.
2. `Coverage and references`: one short row per job mapping proposed assertions
   to existing coverage, the actual gap, source/contract `file:line` references,
   reuse and the reason for any separate test. Record applicable pitfall IDs.
3. `Source hashes`: SHA-256 for each directly relevant source/test before and
   after preparation. Inspect current files rather than restoring baseline bytes.
   If a source changes, retain the observation and flag the affected job
   `SOURCE_CHANGED`; do not force a patch against concurrent edits.
4. `Proposed patches`: two complete fenced `diff` blocks, one cumulative J01/J02
   patch and one cumulative J03/J04 patch. Use repository-relative `a/` and `b/`
   paths and normal unified diff context. Do not provide only prose or ellipses.
5. `Checks actually performed`: commands, exit codes and retained failures.
   Save each exact patch temporarily under `/private/tmp` and run
   `git apply --check <patch>` WITHOUT applying it. Record SHA-256 of each exact
   patch and its base source. Explicitly state runtime tests were not run.
6. `For the primary verifier`: any unresolved point; otherwise `None`.

If one member of a two-job patch is blocked, include only the prepared change and
state the omission. Keep jobs independent; no speculative fixes or scope growth.
Finish by replying with the absolute RESULTS.md path and four job statuses.

## Verification after the receiving agent finishes

The primary agent will inspect source drift, coverage, patch isolation and
independent expectations before applying anything. The existing reusable model
entry point is `node --test tests/roads/client.test.mjs`; it already imports the
recorder tests. Run it once with the project's supported Node/toolchain after
integration, retaining exact command/output/hashes and separate first failures.
Do not separately repeat the recorder test through a second entry point.

These are test-only proposals. Before any broader native/browser/CI regression,
the verifier must inspect the affected harness input closures, required gates and
exact-current reusable evidence, record the selected scope/runtime in the owning
implementation record, and explain any material expansion. No prior browser or
native result becomes a fresh pass merely because these model tests pass. Full
original/product/authenticated/source/India/device/operator/production gates stay
open. No completion-only lessons or cleanup is due for preparing this file.

## Starting source snapshot

Hashes below identify the preparation snapshot only. Re-read the current files;
never reset work to these bytes. The designated RESULTS.md does not exist yet;
the receiving agent creates it.

Snapshot recorded at UTC: 2026-10-24T16:29:54.959530+00:00.

| Source | SHA-256 |
| --- | --- |
| `apps/web/src/roads/client.ts` | `4d902819e40cc35963a9c5f18cfacf69eeead96f7614d10131ae51fc3aa5f841` |
| `internal/roads/store.go` | `d8b9516af21ec991de1ed2dd52adcf7093f4387c1cec5d798792097f14e478ae` |
| `tests/roads/client.test.mjs` | `2e5396d75f22ee9c02521f669e455a5ea219780279a387cfef348c99360f26cf` |
| `tests/roads/response-capture.test.mjs` | `0dd89f305a3c3233ee81a328bc0a046b04031e09ae91f84c78b57ca5704cc45a` |
| `tests/e2e/roads/response-capture.ts` | `9be2a2e8b03337c45c0ccf0b9df86fbdea1f1b70ccf262c600cd71ec61ecbab2` |
| `tests/e2e/roads/selection.spec.ts` | `0e70a7f3a5a2468be0602a9feb33406e07df94d502ae7bfa6b211c0de67e2a61` |
| `docs/development/ROAD-SELECTION.md` | `1070108c44db7d6766137d3efed5072cfa0fbb0655d73f70985cbe412d8f379c` |
