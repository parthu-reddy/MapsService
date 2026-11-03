# Maps work first; long runs and identity/gateway at the end

**Ownership update — 2 November 2026:** [Identity/gateway-only Java boundary](18-IDENTITY-ONLY-JAVA-BOUNDARY.md). The user explicitly authorises this Maps agent to fix/test unrelated Java map-building code. Earlier blanket Java restrictions and the Java-owner-only disposition of JAVA-COUNTRY-01 are superseded. IdentityService/ApiGateway and shared authentication code/services remain with their owner at the end; source reviews and long validation retain their separate deferrals.

Direct user instruction, **2 November 2026**: record the observed delays, defer
long-running tasks until the remaining Maps work is ready, and include Java work
at the end. This updates execution order, not the original acceptance results.

## Execution order

1. Work through the current 47-row Maps queue: finish independent non-Java
   implementation and its affected short contract, unit, native and browser checks
   where prerequisites permit. Continue ready work without waiting for deferred
   performance runs. Keep source/reviewer and protected-product dependencies
   visible in their owning records.
2. At the final validation stage, resume the independent long-running Maps
   load, stress, soak, capacity and build-interference procedures against the
   final applicable inputs. Recheck measured host resources before execution;
   run heavy fixtures serially. Retain the original rates, durations, latency,
   correctness, resource and interference requirements.
3. Leave Java IdentityService/ApiGateway work and Maps integration to the Java
   owner at the end. Then execute the combined identity, private-workflow,
   security and recovery checks, including long runs whose actual prerequisites
   require Java. Independent Maps performance work does not establish combined
   Java acceptance. Physical-device checks remain separate under amendment 16.

The Maps agent must not modify IdentityService/ApiGateway Java source,
configuration, shared authentication/signing libraries or their running services. Maintain [the Java handoff](../integration/JAVA-CHANGE-REQUIREMENTS.md)
and follow [the reuse plan](15-JAVA-IDENTITY-GATEWAY-REUSE.md). This scheduling
instruction does not start Java work now or change the exact dependency graph.

## Deferred performance work

Defer further full P13-T011 load retries now. Its uncompleted baseline,
candidate-build, actual resource-exhaustion, interference and recovery assertions
remain due at the final validation stage. P14-T023 stays unfinished while its
applicable passing rated/soak A run and changed-version B evidence are missing.
Schedule sustained P14 load/stress/soak, production-size build interference and
capacity measurements at that same final stage when their individual prerequisites
are ready. Do not rerun them merely because a new session starts.

Short affected checks still belong beside the implementation they verify.
Deferral is not a pass, scope removal, capacity rating or permission to waive a
source/operator/identity prerequisite. Keep separate implementation readiness
and original acceptance status; the remaining count only falls on a verified
original pass. **No acceptance count changes follow from this amendment.**

## Recorded delay: P13-T011, 2 November 2026

The prescribed local public workload is 200 actual map-tile reads plus 5 native
route calculations per second. It requires a 30-minute baseline, followed by
candidate-build, scratch-exhaustion and recovery windows. It is separate from
full mixed Java workload, production capacity and eight-hour soak acceptance.

The latest attempt passed its 30-second readiness window: 6,150 requests,
zero failures/late offers, map p95 7.816 ms and route p95 28.395 ms. The baseline
then stopped after 365.222 seconds. At sequence 74,779, the generator offered a
request 362.498 ms late against the unchanged 250 ms scheduling limit. Before
cancellation, 74,761 baseline responses were correct; the 18 cancellation
outcomes and the one unsent late offer remain retained. Baseline p95 was
8.228 ms for maps and 29.470 ms for routes; those passing percentiles do not
rescue an incomplete/late workload. The candidate build had not started.

The generator recorded a 465.830 ms maximum event-loop delay, no evidence-writer
failure and no cgroup OOM. These observations do not establish a generator, GC,
database, Docker or host root cause. A separate 30-second controlled HTTP
calibration completed 6,150 requests; it is diagnostic support, not Maps capacity.
Record and investigate the delay at the deferred validation stage, without
loosening any timing/correctness criterion or treating canceled work as success.

Exact first failures, policies, raw responses and cleanup receipts:

- [Current checkpoint](../../evidence/acceptance/non-java-nine/20261102T072249.346252Z/CURRENT-RUN.json).
- [Actual failed Maps run](../../evidence/P13/build-isolation-runs/20261102T073124.268456Z/report.json).
- [Standalone generator calibration](../../evidence/acceptance/non-java-nine/20261102T072249.346252Z/calibration-retry/calibration-checks.json).

The separate controller defect (worker pinned to CPU 5 but inspected against
CPU 3) is corrected and covered by a test-first regression. It did not cause
the observed baseline scheduling stall. Java and production services were not
changed. Counts remain 396/507 scoped passes, 57/168 delivery procedures complete,
111 unfinished including 47 Maps; production readiness remains false.

## Source reviews remain parked — 2 November 2026

After requesting the next batch, the user explicitly answered **“Keep source
reviews parked.”** Do not resume source-admission or data-quality reviews for
the supplied map, search, postal or terrain data under that request. Preserve
the uploads, existing source selection, review packets and unresolved criteria.
Java work remains at the end, and long-running validation remains deferred.

The reviewed47-row queue currently contains30Java/protected-workflow rows,
8source-dependent rows,4non-Java long-validation rows, and5other final gates.
The source-dependent rows are P01-T013, P07-T030, P09-T030, P11-T001, P11-T004,
P12-T006, P12-T032 and P15-T022. The long-validation rows are P13-T011,
P14-T018, P14-T021 and P14-T023. The other final gates are P15-T001, P15-T002,
P15-T020, P15-T026 and P15-T027; their current source/integration/capacity,
deployment/security inventory or independent-operator prerequisites remain
missing. Their classification does not establish that every component is done.

There is no dependency-ready nine-procedure batch under these deferrals. Do not
relabel parked/blocked originals as passes or select them as ready solely to
reach nine. Independent preparation may continue where useful, but does not
close these original procedures. Counts remain396/507scopedpasses,57/168delivery
complete,47Mapsproceduresunfinished; no new acceptance pass. Exact original
criteria, dependencies and current blockers: [readiness review](../../evidence/planning/next-nine-readiness/20261102T075317.171609Z/report.json).

## Technical India-build repair work — 2 November 2026

The user separately requested fixes for India build errors and omitted content.
Blocked original acceptance rows do not mean all build engineering is complete.
The omission investigation and tiny fixtures are recorded in
[the repair handoff](../../evidence/P04/india-omission-investigation/20261102T080019.585396Z/REPAIR-HANDOFF.md). The current map profile is Java code;
the user now authorises its direct fix here under amendment18. Source
admission reviews stay parked, long acceptance stays deferred, and no country
rebuild is started. Preserve the1816omissions and all failed/successful build
evidence until actual representation-specific repair and QA are verified.
