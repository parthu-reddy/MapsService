# Four small MapsService tasks for another agent

Created: 24 October 2026. Owner: P10-W03 / OG19. This is a preparation handoff,
not a new implementation phase or an acceptance record.

## Read this first

Workspace: `/Users/parthureddy/Documents/MapsService.nosync`.
All source paths below are relative to that workspace.

Read repository `AGENTS.md`, the current checkpoint at the top of `PROGRESS.md`,
`docs/testing/AUTOMATION.md`, the common-pitfalls table and relevant CP-001/002/006/018
entries. Read the current OG19 plan/checklist/validation and relevant implementation
record at:
`phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/`.
Follow any exact prerequisite/lesson references needed by the proposed assertions.
These instructions narrow this batch to proposals; they do not authorize acceptance
updates or changes to the application.

The intended work is four short sequential jobs. Finish one and save its result
before starting the next. Do not spawn agents or create chats. If current coverage
already exists, report its exact assertion and skip the duplicate proposal. A
blocked or ambiguous task does not stop independent tasks.

## Output destination and permitted changes

Write all findings, hashes, commands and proposed diffs to this single file:

`/Users/parthureddy/Documents/MapsService.nosync/docs/development/agent-handoffs/2026-10-24-small-jobs/RESULTS.md`

Only edit that results file in the repository. Leave this task file unchanged.
Temporary scratch files under `/private/tmp` are allowed for preparing/checking
patches. Put the final complete unified diffs inline in RESULTS.md, so the reviewer
needs no additional output files. Do not apply patches to the shared checkout.
Do not edit application sources, tests, plans, checklists, trackers, evidence,
original documents or other agents' changes. Do not commit, stage, install tools,
start Docker/browsers/servers, or run test/regression suites for this batch.

Read-only commands such as `rg`, source reads, `git status`, SHA-256 calculation
and `git apply --check` on scratch patch files are sufficient. A patch dry run is
not compilation or a passing test. Label proposed changes PREPARED_UNTESTED.
Never claim zero runtime overhead without measurement.

Another chat owns rendered road pagination. Do not implement pagination, change
browser tests, or reproduce its work. The three earlier malformed-cursor patches
have been applied and have an owning runtime report; do not prepare them again.
The template-unavailability browser patch is already retained under
`evidence/P10/road-template-preparation/20261024-unavailable-ui/`; do not duplicate it.

## S01 — Client page-size boundary assertions

Destination of the proposal: `tests/metadata/client.test.mjs`.
Read its existing tests, `apps/web/src/metadata/client.ts` and the 20-item list
contract in `docs/development/METADATA-EDITOR.md`.

Extend the existing test named `snapshot hash and page validation reject identity
ambiguity`, preserving its snapshot, duplicate-ID and malformed-cursor assertions.
Propose explicit acceptance for 0, 19 and 20 items and rejection for 21 items.
Use independently constructed distinct valid UUIDs and revision 1 throughout;
keep every non-target constraint valid (CP-001). For example, construct IDs with a
fixed valid UUID prefix and a 12-digit counter. Do not reuse one ID across the
boundary fixture, because that would test duplicate rejection instead of size.
Do not add a new test, fixture, dependency or application behavior.

Output: a brief assertion-to-existing-coverage table, the small proposed addition
and relevant contract/source line references. Aim for at most 20 added lines.
No runtime execution is requested.

## S02 — Client revision validation assertions

Same destination and existing test as S01; share its imported `page` helper and
fixture ID. Review current coverage first.

Use one otherwise-valid page item. Propose acceptance of revision 1 and revision 7,
and rejection of these explicit revision values: 0, -1, 1.5,
9007199254740992 (above JavaScript's safe integer range), and the string `"1"`.
Each rejection must target only its revision value. The expectations come from
positive integral, safely represented revision references; do not calculate the
expected outcome by copying the production validation condition. If the owning
contract does not establish an expectation, record NEEDS_OWNER_DECISION instead
of changing the contract or inventing a test result.

Keep S01's size cases separate from these one-item cases. Preserve existing
assertions. Output a short coverage table and a small proposed addition, at most
15 added lines. Produce ONE cumulative client-test patch covering S01 and S02,
against a single recorded base file, rather than two overlapping patches.

## S03 — Assert the road-template error code

Destination of the proposal: `internal/roads/editor_native_integration_test.go`.
Read its current `runRoadMetadataEditor` helper, `internal/roads/editor.go`,
`internal/metadata/http.go`, and the road-template contract in the development
guide. Confirm the existing `GET templates` assertion checks status 422 and
no-store, and whether its response code is already asserted elsewhere in this
road inventory.

If missing, propose replacing only the existing status-only call with capture and
JSON decoding of that SAME response. Require the decoded `code` field to equal
`TEMPLATES_UNAVAILABLE`. Reuse the existing seven-argument call helper, existing
`encoding/json` import and owned fixture. Preserve the 422/no-store checks by
continuing to use that helper. Do not add a second request, new fixture or test.
Use a small local response struct or map and check decoding errors. Aim for at
most 12 added lines. Do not change HTTP behavior or template ownership.

Output: the exact existing coverage/reference, reason the error-code assertion
adds distinct value, and its own complete proposed unified diff. Native execution
remains for the owning verifier's next applicable run.

## S04 — Short guide-status clarity review

Read only the road listing, mutation-authority, stale-editor and pagination
continuation paragraphs in `docs/development/METADATA-EDITOR.md`. Compare them
with current `PROGRESS.md` and the OG19 plan/checklist/implementation record.

Report at most THREE places where current versus historical scope is unclear.
For each, give exact file:line references, the current wording, the supporting
owner reference, and one suggested clarification sentence. Explicitly distinguish:

- a historical checkpoint that correctly retains its original scope;
- a current instruction or status that might mislead a reader;
- a full-original acceptance gate that remains open despite bounded verification.

Do not label historical or full-original statements wrong merely because a
bounded slice now passes. Do not rewrite historical records or claim completion.
If there is no real ambiguity, say so. Limit this task's narrative to 250 words.
No document patch or shared-file edit is requested.

## How to record results for verification

Use the existing RESULTS.md headings. For each task provide:

1. Status: PREPARED_UNTESTED, ALREADY_COVERED, NEEDS_OWNER_DECISION or SOURCE_CHANGED.
2. Exact reviewed test/contract references (file:line), a small coverage table,
   and a clear description of what is new versus reused. Quote source exactly;
   label paraphrases. Do not infer exact fixture counts from lower-bound tests.
3. Reviewed input hashes, recorded before reading and after preparing output.
   If a source changes during preparation, retain the earlier observation and
   mark the affected proposal SOURCE_CHANGED until reviewed again. Never reset
   or overwrite concurrent work.
4. Commands actually executed, exit codes, retained failures and elapsed time
   if measured. Do not invent passing commands or runtime savings.

Put one cumulative S01+S02 diff and one S03 diff in the designated fenced `diff`
blocks. Use repository-relative `a/` and `b/` patch paths. Check each against the
current checkout with `git apply --check`, without applying it. Record the patch
text's SHA-256 and base source SHA-256. If source drift prevents checking, record
that honestly; do not force-apply or alter the checkout.

Save results after each task. Keep earlier failure attempts in separate entries.
Leave the verifier decision section untouched. At completion, reply with only the
absolute RESULTS.md path and the four task statuses. The primary agent will
review the report, decide what to integrate and arrange applicable runtime gates.

## Source hashes when this handoff was created

These identify the initial review snapshot, not a requirement to restore old
bytes. Recheck current sources and coverage before proposing anything.

| Source | Initial SHA-256 |
| --- | --- |
| `tests/metadata/client.test.mjs` | `b3a0b06053b131b408cd8b692b005ba6318a9e55aa9d69d0989872b1363a7df2` |
| `apps/web/src/metadata/client.ts` | `b3ecefa3e2e76239a4b41cef58266401160cb8304ddf43a40019581a61c0c1fe` |
| `internal/roads/editor_native_integration_test.go` | `646c40f377b9801ea8dda47dd656b6e9165d3999d269eac3a88877e12f5c78d3` |
| `internal/metadata/http.go` | `2524cec3de7fb9c0108459c78bb44cbc978c01621790b7c56481f4181a5c9d7d` |
| `internal/roads/editor.go` | `3ad230812255c5e8538965785967810b17b1336b0b3cfd39d26ef2c6b3663e10` |
| `docs/development/METADATA-EDITOR.md` | `a8ee1148166cfb244b91e0371f386362474e49d62bb700bd3676e81184159728` |

Created at UTC: 2026-10-24T11:25:07.932746+00:00.
