# MapsService small jobs batch 2 results — 24 October 2026

Task instructions: [TASKS.md](TASKS.md).
Batch status: COMPLETED. All four jobs prepared sequentially; proposals remain unapplied and runtime-untested (`PREPARED_UNTESTED`).

## Summary

- **J01**: `PREPARED_UNTESTED` — Propose road-list page boundary (0, 19, 20 accept, 21 reject), duplicate ID rejection, and cursor validation in a new dedicated `roadPage` client test.
- **J02**: `PREPARED_UNTESTED` — Propose 256-byte multi-byte label boundary validation (U+00E9 precomposed accept, 257-byte reject) with independent TextEncoder assertions and exact label preservation in the same `roadPage` test.
- **J03**: `PREPARED_UNTESTED` — Propose extending the streamed success test with an exact 2,097,152-byte (2 MiB) ASCII JSON string limit fixture asserting capture success, byte count, and unconsumed original response body equality.
- **J04**: `PREPARED_UNTESTED` — Propose extending the fault/completeness test with three exact-counter cases distinguishing missing raw bodies, extra duplicates, and captured empty string bodies.

## Coverage and references

| Job | Proposed Assertions | Existing Coverage | Actual Gap | Source & Contract References | Reuse & Separate Test Rationale | Applicable Pitfalls |
| --- | --- | --- | --- | --- | --- | --- |
| J01 | Accept 0, 19, 20 items (check `items.length`); reject 21 distinct items (`/Road list is invalid/`); reject duplicate IDs in 2-item page; accept valid `next_after: id`; reject `next_after: 'not-a-uuid'`. | `tests/roads/client.test.mjs:4-8` covers `fraction`, `clipped`, `selection`, `catalog`, `snapshot`; no `roadPage` import or tests. `tests/e2e/roads/selection.spec.ts:47` exercises browser UI selection, not client schema validation. | No unit coverage for `roadPage` response validation, page boundaries, duplicate ID detection, or cursor validation. | `apps/web/src/roads/client.ts:17`<br>`docs/development/ROAD-SELECTION.md:6-7` | Reuses existing `test`, `assert`, valid fixture `id` (`tests/roads/client.test.mjs:5`). Separate test required because road-list response validation is a distinct client contract from percentage parsing, curve geometry, and snapshot identity. | CP-001 (isolate page bound with distinct valid UUIDs and valid labels), CP-002 (independent item counts and error matcher), CP-018 (review existing coverage first). |
| J02 | Accept `'é'.repeat(128)` (256 UTF-8 bytes); reject `'é'.repeat(128) + 'a'` (257 UTF-8 bytes); independently assert UTF-8 byte lengths with `TextEncoder`; assert accepted label preserved exactly. | None in `tests/roads/client.test.mjs`. | No unit test for 256-byte road label boundary or UTF-8 multi-byte encoding verification. | `apps/web/src/roads/client.ts:17`<br>`internal/roads/store.go:38` (`CreateRoad` 256-byte bound) | Same new `roadPage` test as J01. Reuses fixture `id`, global `TextEncoder`, and `/Road list is invalid/` matcher. No extra test file or dependency. | CP-001 (isolate label byte boundary using single valid item without cursor), CP-002 (derive byte lengths independently via TextEncoder), CP-018 (consolidate in J01 test). |
| J03 | Exact 2 MiB (2,097,152 ASCII bytes) JSON body capture: 1 captured row, exact raw text, `bytes === 2097152`, no failure, original Response returned, 1 request, original body readable/equal, pending captures drained. | `tests/roads/response-capture.test.mjs:19-32` tests streamed small JSON; `tests/roads/response-capture.test.mjs:35-40` tests rejection at 2 MiB + 1 byte (`capture_size_limit`). | No test for inclusive upper bound (exact 2,097,152 bytes) succeeding without size-limit failure. | `tests/roads/response-capture.test.mjs:19-32`<br>`tests/e2e/roads/response-capture.ts:25`<br>`docs/development/ROAD-SELECTION.md:37-38` | Extends existing streamed success test at its end with an independent local fixture and rows array. Does not shift fault test row indices (`rows[0]..rows[2]`). Reuses `setup`, `url`, `new Response`. | CP-001 (isolate boundary with independent local rows array), CP-002 (exact literal byte count and string oracle), CP-014 (observe inclusive body limit while preserving original response), CP-018 (extend existing test). |
| J04 | Three `captureCompleteness` cases with `assert.deepEqual` and literal objects: missing raw body (`failures: 1`), extra duplicate response (`unexpected: 1`), captured empty string body (`complete: true`). | `tests/roads/response-capture.test.mjs:49-53` tests missing protocol response, failure field, key mismatch, and matched duplicates. | No test distinguishing missing body (`failures: 1`) from missing protocol item (`missing: 1`), unexpected extra duplicate (`unexpected: 1`), or empty body string (`raw_body: ''`) completeness. | `tests/roads/response-capture.test.mjs:49-53`<br>`tests/e2e/roads/response-capture.ts:48-56` | Extends existing fault/completeness test with literal expected objects. Reuses `captureCompleteness` import. | CP-002 (hand-computed independent counter expectations rather than copying counting algorithm), CP-014 (distinguish body presence from inventory row presence), CP-018 (extend existing test). |

## Source hashes

All sources checked before and after preparation. Zero source drift observed across all seven files.

| Source | Initial Snapshot SHA-256 | Post-Preparation SHA-256 | Status |
| --- | --- | --- | --- |
| `apps/web/src/roads/client.ts` | `4d902819e40cc35963a9c5f18cfacf69eeead96f7614d10131ae51fc3aa5f841` | `4d902819e40cc35963a9c5f18cfacf69eeead96f7614d10131ae51fc3aa5f841` | Unchanged |
| `internal/roads/store.go` | `d8b9516af21ec991de1ed2dd52adcf7093f4387c1cec5d798792097f14e478ae` | `d8b9516af21ec991de1ed2dd52adcf7093f4387c1cec5d798792097f14e478ae` | Unchanged |
| `tests/roads/client.test.mjs` | `2e5396d75f22ee9c02521f669e455a5ea219780279a387cfef348c99360f26cf` | `2e5396d75f22ee9c02521f669e455a5ea219780279a387cfef348c99360f26cf` | Unchanged |
| `tests/roads/response-capture.test.mjs` | `0dd89f305a3c3233ee81a328bc0a046b04031e09ae91f84c78b57ca5704cc45a` | `0dd89f305a3c3233ee81a328bc0a046b04031e09ae91f84c78b57ca5704cc45a` | Unchanged |
| `tests/e2e/roads/response-capture.ts` | `9be2a2e8b03337c45c0ccf0b9df86fbdea1f1b70ccf262c600cd71ec61ecbab2` | `9be2a2e8b03337c45c0ccf0b9df86fbdea1f1b70ccf262c600cd71ec61ecbab2` | Unchanged |
| `tests/e2e/roads/selection.spec.ts` | `0e70a7f3a5a2468be0602a9feb33406e07df94d502ae7bfa6b211c0de67e2a61` | `0e70a7f3a5a2468be0602a9feb33406e07df94d502ae7bfa6b211c0de67e2a61` | Unchanged |
| `docs/development/ROAD-SELECTION.md` | `1070108c44db7d6766137d3efed5072cfa0fbb0655d73f70985cbe412d8f379c` | `1070108c44db7d6766137d3efed5072cfa0fbb0655d73f70985cbe412d8f379c` | Unchanged |

## Proposed patches

### Cumulative patch for J01 and J02 (`tests/roads/client.test.mjs`)

Status: `PREPARED_UNTESTED`.
Base source SHA-256: `2e5396d75f22ee9c02521f669e455a5ea219780279a387cfef348c99360f26cf`.
Patch file: `/private/tmp/batch2-patches/j01_j02_cumulative.patch`.
Patch text SHA-256: `27615377cf5bef837853d746d905cfb0143efaa1e35a16b366ff843c7abac9eb`.

```diff
--- a/tests/roads/client.test.mjs
+++ b/tests/roads/client.test.mjs
@@ -1,8 +1,23 @@
 import {test} from 'node:test';import assert from 'node:assert/strict';import {registerHooks} from 'node:module';
 import './response-capture.test.mjs';
 registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/roads/')&&s==='../areas/response'?s+'.ts':s,c);}});
-const {fraction,clipped,selection,catalog,snapshot}=await import('../../apps/web/src/roads/client.ts');
+const {fraction,clipped,selection,catalog,snapshot,roadPage}=await import('../../apps/web/src/roads/client.ts');
 const id='12345678-1234-4123-8123-123456789abc',e={edge_id:'18446744073709551615',segment_id:'a',road_id:id,forward:true,carriageway:'north',level:0,node_ids:['a','b'],geometry:[[0,0],[1,1]],shape:[[0,0],[0,1],[1,1]]},c={road_id:id,graph_release:'graph',profile_release:'profile',catalog_sha256:'a'.repeat(64),edges:[e]};
 test('exact decimal percentages reject malformed and out of range tokens',()=>{for(const [input,want]of [['0',0],['0.0001',1],['12.3403',123403],['99.9999',999999],['100',1000000]])assert.equal(fraction(input),want);for(const value of ['-1','1e1','NaN','0.00001','100.0001','01',' 2'])assert.throws(()=>fraction(value));});
 test('curved clipping retains its corner and reversed path order without enlarging point scope',()=>{catalog(c);const p=clipped(e,250000,750000);assert.equal(p.length,3);assert.deepEqual(p[1],[0,1]);assert.ok(p[0][1]>.49&&p[0][1]<.51);assert.ok(p[2][0]>.49&&p[2][0]<.51);assert.deepEqual(clipped(e,750000,250000),p.toReversed());assert.equal(clipped(e,500000,500000).length,1);const v=selection(c,[{edge_id:e.edge_id,from_ppm:123403,to_ppm:873543}],'interval','selected');assert.equal(v.spans[0].edge_id,'18446744073709551615');assert.throws(()=>selection(c,[{edge_id:e.edge_id,from_ppm:750000,to_ppm:250000}],'interval','selected'));assert.throws(()=>catalog({...c,edges:[{...e,edge_id:18446744073709551615}]}));});
 test('road snapshots require exact hashes and safe saved identities',async()=>{const v={document_json:'{}',document_sha256:'a'.repeat(64)};await assert.rejects(snapshot(v),/identity mismatch/);assert.throws(()=>catalog({...c,edges:[e,e]}));});
+test('road list pages validate item bounds, duplicate identity, cursors and UTF-8 label byte limits',()=>{
+ const pageItems=n=>Array.from({length:n},(_,i)=>({id:`12345678-1234-4123-8123-${String(i+1).padStart(12,'0')}`,label:'Road'}));
+ assert.equal(roadPage({items:pageItems(0)}).items.length,0);
+ assert.equal(roadPage({items:pageItems(19)}).items.length,19);
+ assert.equal(roadPage({items:pageItems(20)}).items.length,20);
+ assert.throws(()=>roadPage({items:pageItems(21)}),/Road list is invalid/);
+ assert.throws(()=>roadPage({items:[{id,label:'Road'},{id,label:'Road'}]}),/Road list is invalid/);
+ assert.equal(roadPage({items:pageItems(1),next_after:id}).next_after,id);
+ assert.throws(()=>roadPage({items:pageItems(1),next_after:'not-a-uuid'}),/Road list is invalid/);
+ const enc=new TextEncoder(),validLabel='é'.repeat(128),invalidLabel=validLabel+'a';
+ assert.equal(enc.encode(validLabel).length,256);
+ assert.equal(enc.encode(invalidLabel).length,257);
+ assert.equal(roadPage({items:[{id,label:validLabel}]}).items[0].label,validLabel);
+ assert.throws(()=>roadPage({items:[{id,label:invalidLabel}]}),/Road list is invalid/);
+});
```

### Cumulative patch for J03 and J04 (`tests/roads/response-capture.test.mjs`)

Status: `PREPARED_UNTESTED`.
Base source SHA-256: `0dd89f305a3c3233ee81a328bc0a046b04031e09ae91f84c78b57ca5704cc45a`.
Patch file: `/private/tmp/batch2-patches/j03_j04_cumulative.patch`.
Patch text SHA-256: `b677765f91709b8cde9f94639dd6fc58a3cbf3ca327c9cd0a7b805981d210abe`.

```diff
--- a/tests/roads/response-capture.test.mjs
+++ b/tests/roads/response-capture.test.mjs
@@ -29,6 +29,18 @@
  assert.equal(rows[0].raw_body,raw);assert.equal(rows[0].bytes,bytes.length);
  assert.equal(await actual.text(),raw);assert.equal(rows[0].failure,undefined);
  assert.equal(fixture.window.__mapsRoadCaptures.size,0);
+ const limitBody='"'+'x'.repeat(2097150)+'"',limitRows=[];
+ const limitResponse=new Response(limitBody);
+ const limitFixture=setup(limitResponse,async entry=>limitRows.push(entry));
+ const limitActual=await limitFixture.window.fetch(url);
+ assert.equal(limitRows.length,1);
+ assert.equal(limitRows[0].raw_body,limitBody);
+ assert.equal(limitRows[0].bytes,2097152);
+ assert.equal(limitRows[0].failure,undefined);
+ assert.equal(limitActual,limitResponse);
+ assert.equal(limitFixture.requests(),1);
+ assert.equal(await limitActual.text(),limitBody);
+ assert.equal(limitFixture.window.__mapsRoadCaptures.size,0);
 });
 
 test('recorder size/read/sink failures retain safe causes and cannot silently pass completeness',async()=>{
@@ -51,4 +63,7 @@
  assert.equal(captureCompleteness([{key:'same'}],[{key:'same',failure:'capture_size_limit'}]).complete,false);
  assert.equal(captureCompleteness([{key:'same'}],[{key:'other',raw_body:'{}'}]).complete,false);
  assert.equal(captureCompleteness(p,[{key:'same',raw_body:'{}'},{key:'same',raw_body:'{}'}]).complete,true);
+ assert.deepEqual(captureCompleteness([{key:'same'}],[{key:'same'}]),{complete:false,protocol_responses:1,captured_responses:1,missing:0,unexpected:0,failures:1});
+ assert.deepEqual(captureCompleteness([{key:'same'}],[{key:'same',raw_body:'{}'},{key:'same',raw_body:'{}'}]),{complete:false,protocol_responses:1,captured_responses:2,missing:0,unexpected:1,failures:0});
+ assert.deepEqual(captureCompleteness([{key:'same'}],[{key:'same',raw_body:''}]),{complete:true,protocol_responses:1,captured_responses:1,missing:0,unexpected:0,failures:0});
 });
```

## Checks actually performed

1. Initial source hash verification:
   - Command: `shasum -a 256 apps/web/src/roads/client.ts internal/roads/store.go tests/roads/client.test.mjs tests/roads/response-capture.test.mjs tests/e2e/roads/response-capture.ts tests/e2e/roads/selection.spec.ts docs/development/ROAD-SELECTION.md`
   - Exit code: `0`
   - Outcome: All 7 files matched starting snapshot hashes exactly.
2. J01/J02 patch generation and dry-run check:
   - Command: `diff -u --label a/tests/roads/client.test.mjs --label b/tests/roads/client.test.mjs tests/roads/client.test.mjs /private/tmp/batch2-patches/client.test.mjs.mod > /private/tmp/batch2-patches/j01_j02_cumulative.patch`
   - Exit code: `1` (standard for differing inputs)
   - Command: `git apply --check /private/tmp/batch2-patches/j01_j02_cumulative.patch`
   - Exit code: `0` (patch applies cleanly against working tree)
   - Command: `shasum -a 256 /private/tmp/batch2-patches/j01_j02_cumulative.patch`
   - Exit code: `0`, SHA-256: `27615377cf5bef837853d746d905cfb0143efaa1e35a16b366ff843c7abac9eb`
3. J03/J04 patch generation and dry-run check:
   - Command: `diff -u --label a/tests/roads/response-capture.test.mjs --label b/tests/roads/response-capture.test.mjs tests/roads/response-capture.test.mjs /private/tmp/batch2-patches/response-capture.test.mjs.mod > /private/tmp/batch2-patches/j03_j04_cumulative.patch`
   - Exit code: `1` (standard for differing inputs)
   - Command: `git apply --check /private/tmp/batch2-patches/j03_j04_cumulative.patch`
   - Exit code: `0` (patch applies cleanly against working tree)
   - Command: `shasum -a 256 /private/tmp/batch2-patches/j03_j04_cumulative.patch`
   - Exit code: `0`, SHA-256: `b677765f91709b8cde9f94639dd6fc58a3cbf3ca327c9cd0a7b805981d210abe`
4. Post-preparation source hash verification:
   - Command: `shasum -a 256 apps/web/src/roads/client.ts internal/roads/store.go tests/roads/client.test.mjs tests/roads/response-capture.test.mjs tests/e2e/roads/response-capture.ts tests/e2e/roads/selection.spec.ts docs/development/ROAD-SELECTION.md`
   - Exit code: `0`
   - Outcome: All hashes unchanged; zero source drift.
5. Repository state verification:
   - Command: `git status --porcelain`
   - Exit code: `0`
   - Outcome: Only this `RESULTS.md` output file was created. No source files, tests, plans, or trackers were modified.

**Runtime tests were not run.** Proposed patches remain unapplied and are strictly labeled `PREPARED_UNTESTED`.

## For the primary verifier

None.

## Primary-agent verification — 25 October 2026

The preparation statuses above are retained as the receiving agent's original
report. Current reviewed outcomes:

| Job | Verifier status | Result |
| --- | --- | --- |
| J01 | VERIFIED_APPLIED | Exact page counts, duplicate identity and cursor cases pass in the new dedicated road-list response test. |
| J02 | VERIFIED_APPLIED | Literal U+00E9 gives independent 256/257-byte boundaries; accepted label bytes remain exact. |
| J03 | VERIFIED_APPLIED | Exactly 2,097,152 bytes capture successfully with one request, original response/body and drained pending set. |
| J04 | VERIFIED_APPLIED | All three literal completeness-counter expectations pass; prior fault assertions remain. |

All seven reported source hashes still matched at integration. Both exact patch
hashes matched the fenced diffs and applied cleanly without amendments. The
existing `node --test tests/roads/client.test.mjs` entry point ran ONCE on pinned
Node v24.16.0: **6 tests passed, 0 failed, 0 skipped**, 0.260 seconds subprocess
time (198.484 ms reported by Node). Existing imports, fixture isolation and every
earlier assertion remain. No application or recorder implementation changed.

J03's 2 MiB limit is the observer instrumentation contract in CP-014 and
`tests/e2e/roads/response-capture.ts`; the application request-size discussion in
the road-selection guide is a separate contract. The report's historical claim
that only RESULTS.md was created is not independently provable from the shared
checkout's already-dirty Git status; verification relies on exact source hashes
and the bounded patch contents instead.

[Node command/output and exact inputs](../../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/node-models.json)
and [test-only proof continuations](../../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/continuations/receipt.json)
retain the current result. All 231 inventoried application runtime files remain
unchanged. Three affected canonical proofs preserve their original bytes and
historical execution scope. No fresh native/browser or full original/product/
source/India/device/operator/production acceptance is claimed.

Final plan/execution consistency and source-preservation results are retained in
`evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/report.json`.

**Final verification: PASSED.** All 75 plan checks, execution integrity, contract
consistency, whitespace and final source/proof preservation pass. Main task/next
action, all work/scenario statuses, active release and resources remain unchanged.
[Complete verification receipt](../../../../evidence/P10/small-agent-batch2-integration/20261025T000452.709197Z/report.json).
