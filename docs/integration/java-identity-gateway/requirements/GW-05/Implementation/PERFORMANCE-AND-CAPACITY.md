# GW-05 Performance implementation and measurement plan

## Design priority

Reuse the current Java services and shared libraries through a small adapter.
Performance work must preserve current identity, grants, exact write receipts
and public transport behavior. The existing end-to-end targets include the
identity integration at the declared protected-operation boundary.

## 1 Establish the actual request cost

Trace one real protected request through gateway policy, adapter current
validation, Java account/session checks and Go domain work. Count logical
validations, network calls and Redis/SQL operations. Distinguish gateway ingress
authentication from the authoritative current decision used by the domain.

Avoid accidental repeated identity calls from layered filters, object lookups
and parent/child projections. Reuse a verified result only within its agreed
single operation, bounded by the same credential, scope, deadline and generation.
Current resource grants still require their owning domain checks.

A cached credential's signature/key material and a cached current authorization
decision have different revocation consequences. Reuse authenticated key
metadata under its rotation policy. Do not introduce stale positive account/
session decisions to make a performance test pass.

## 2 Model demand before sizing pools

Use this accounting model with actual observed multiplicities.

    identity requests per second
      = protected operations per second * validations per operation
      + visible active tabs / polling interval
          * (session validation + identity checks from registered resource probes)
      + measured login and refresh demand
      + explicitly observed retry and recovery demand

SessionController currently polls every five seconds and uses Promise.all for
registered resource validations. Measure how many scopes are registered and
which calls actually validate identity. Do not infer one identity request per
tab or per external operation without inspecting the complete path.

For planning, mean in-flight validation is approximately arrival rate multiplied
by mean service time for a stable observed workload. Add measured burst/failure
headroom and queue limits. This estimate does not replace saturation tests.

Separate steady active-tab traffic from visibility-resume bursts and simultaneous
credential/key expiry. Any jitter, request merging or batching proposal must
preserve the existing responsive-tab clearing bound and current-denial policy.

## 3 Reuse clients and bound resource acquisition

Reuse long-lived configured Java/Go HTTP clients and connection pools.
Measure DNS, TLS handshake, warm keep-alive, connection acquisition and pending
queue time. Return actual maximum connections, pending acquire count, acquire
deadline, idle/lifetime policy and cleanup behavior from the effective profile.

Keep network/Redis/DB waits off the reactive Gateway event loop. If an unavoidable
blocking adapter is proposed, give it an explicitly bounded executor and queue,
and include cancellation, context propagation and overload tests. Servlet and
reactive paths need evidence from their actual runtime models.

Use existing shared defaults only after inspecting the actual application
configuration hierarchy. The inherited 500ms connect, 2000ms read and three-second
limiter must be reconciled with the operation's success and failure budgets.

Official documentation confirms that Gateway supports global and per-route
timeouts with distinct configuration units. Verify the deployed version and
effective setting rather than copying values from a different release.
[Spring Cloud Gateway 4.1 timeout configuration](https://docs.spring.io/spring-cloud-gateway/reference/4.1/spring-cloud-gateway/http-timeouts-configuration.html).

Reactor Netty exposes connection pool and timeout configuration. Inspect the
actual library version and active client when choosing bounds.
[Reactor Netty HTTP client reference](https://projectreactor.io/docs/netty/release/reference/http-client.html).

## 4 Keep the current data path economical

Inspect AuthService, SessionRegistry, PersonSessionVerifier and gateway
revocation/entitlement checks for actual query counts and materialization cost.
Use the existing current-state source. Batch compatible reads when the operation
retains the same consistency and denial semantics.

Review needed indexes and transaction/lock hold time with execution evidence.
Do not add an index, cache or new materialized authority store without showing
the query or contention it solves. Compare actual dependency operations before
and after tuning, including high session-count users and revoke/refresh races.

Measure key/certificate refresh separately from steady verification. Bound
refresh work so a missing key cannot cause an unbounded upstream fetch storm.

## 5 Preserve write and overload semantics

Apply bounded pre-auth admission before validation and verified actor/cost
admission before domain work. The preferred Go cookie path has no verified user
at gateway ingress; use the [canonical quota design](../../MC-02/Implementation/README.md)
instead of assuming a signed user header exists there.
Specify finite 429/503 semantics and retry hints.

Count actual requests across Feign, load-balancer, gateway and application
layers. A retry configuration block does not prove the layer is active.
Automatic mutation retries remain prohibited at the gateway. Durable explicit
retry must reach the existing domain receipt despite any generic Redis duplicate
marker on the adapter path.

During overload, the system sheds excess work while preserving admitted
correctness. Measure post-overload recovery and verify that queued/canceled
work does not consume capacity indefinitely.

## 6 Protect the complete memory and CPU envelope

Measure Java live/peak heap, metaspace, code cache, direct/native buffers,
thread stacks, GC pause/time, event-loop lag, connections and process RSS.
The supplied JVM incident shows that a heap percentage can exceed a container
budget once non-heap is included. Select values from observed load and headroom.

Include Go allocation/RSS/goroutines, Redis/DB memory and connections, routing/
search engine memory, log buffers and disk. Distinguish source builds, serving
and retained rollback data. The four-core/24GB/200GB target is a shared deployment
envelope, not an allocation for every service.

Keep bounded sensitive-safe metrics. Review tracing sampling and export queues
under the real profile. Compare enabled telemetry cost while retaining the
diagnostic observations required for failures and acceptance.

## 7 Measurement sequence and selection

| Stage | Distinct question | Required retained observations |
| --- | --- | --- |
| Component baseline | What does actual current validation cost? | Success/denial/unavailable timings, dependency calls and resource use |
| Combined comparison | What does the Java boundary add to the same Maps operation? | Paired same-data operation timing, full request distributions and call counts |
| Poll/session mix | What do active tabs, refresh and resume bursts add? | Scope count, actual identity multiplier and concurrent requests |
| Cold/warm/hotspot | What changes with cold keys/connections or shared hot accounts? | Latency, cache/key activity, locks and queue/connection pressure |
| Original 60-second smoke | Does the declared 500-rps mix execute correctly? | Attempted/offered/admitted/completed rates, dropped/unsent work and correctness |
| Original rated run | Does the adopted representative tier meet budgets for 30 minutes? | Per-endpoint distributions, error classes, resources and ACL correctness |
| Stress and recovery | Where does saturation occur and can capacity recover? | Bounded queues/admission, shed work and recovery time |
| Cache/instance faults | Can failure avoid stampede and preserve authority? | DB/identity amplification, replica/connection recovery and denied stale results |
| Full soak | Does the complete eight-hour window remain stable? | Resource trends, errors and periodic actual user/ACL probes |
| Build/scaling/cost | Can the measured deployment support isolation and headroom? | Scratch peaks, serving interference, compatible warm instances and failure reserve |
| Changed-input run | Is the final result current after actual tuning? | Genuine passed A, relevant A-to-B change and current impacted B evidence |

Reuse exact-current prerequisites and serialize heavy suites within measured
host limits. A shorter component run cannot close an original long-window or
deployment procedure.

## 8 Report and performance decision

Report p50/p95/p99/max for the full operation and each observed stage.
Percentiles from separate stages cannot simply be added or subtracted to prove
the end-to-end percentile. Use complete request samples and paired traces.

Separate successful, denied, unavailable, overloaded, timed-out and canceled
requests. Account for all attempted work, including generator-unsent/dropped
iterations. Show offered and completed throughput. A failed generator window
cannot be attributed to the service without discriminating evidence.

Record proposed identity latency allocation, its owner agreement, environment,
artifacts, workload, confidence limits and remaining gates. Tune only the
observed bottleneck and verify the affected correctness/compatibility risks
before running the impacted final workload.

## Existing implementation and design boundaries

The current source has reusable session, gateway and shared configuration
components. A current Java/Go validation endpoint, measured allocation and final
connection-pool settings still need the owning contract and runtime proof.

Use single responsibility to keep transport timing separate from identity and
domain decisions. Dependency inversion keeps the validation client measurable
behind a small contract. Apply client reuse, circuit breakers and bulkheads to
actual identified boundaries. Add a cache or interface only for an observed
need with documented semantics.

[Requirement acceptance](../Requirement/PERFORMANCE-AND-CAPACITY.md) ·
[Existing implementation](README.md) ·
[Full plan](../../../00-IMPLEMENTATION-PLAN.md)

## 9 Request-path implementation prerequisites

Apply the [relay concurrency design](../../BR-03/Implementation/README.md) before
measuring integrated throughput: no global mutex around Java/DB I/O, one verified
context per request and a generation check after asynchronous work. Apply the
[job composition design](../../MC-01/Implementation/README.md) to prevent holding
one pool connection while waiting for another. Pool increases cannot fix the
underlying acquisition dependency.

Use [passive-poll rules](../../BR-06/Implementation/README.md) to separate session
verification from Java token refresh and idle activity. As an illustration only,
25 visible tabs with one five-second session check contribute 5 validations/s.
If each has six distinct protected probes requiring one validation, that becomes
35/s; adding the pilot's three protected reads and one write gives 39/s, before
login/refresh, advanced operations or retries. These assumed probe counts are not
measurements. Record the actual scopes, bytes, multipliers and browser sessions.
A test containing only the pilot's one write/s would miss this demand.

For every synchronous operation, record the successful latency allocation,
outer failure deadline, maximum current-decision age, queue/admission wait and
remaining domain/response budget. Prove the relationship on complete samples.
The three-second browser poll deadline includes all session and scope work; two
seconds for each sequential call does not fit that total automatically.
Distinguish ordinary denial from breaker failures, and test invalid-user load
while a valid user and public map keep working.

## 10 Reproducible load accounting and browser checks

Use an open-arrival workload and retain scheduled arrival times. Measure both
scheduled-to-completion and actual-send-to-completion where the generator permits
it, so a slow generator cannot hide queue delay. Record warmup, measured window,
cooldown/drain, per-endpoint sample counts, payload sizes and cache state. Report
all offered work, including work still in flight at the window boundary; do not
average per-instance percentiles. Merge compatible histograms or raw samples with
identical units/buckets and report low-sample limitations for rare endpoints.

Keep accepted-success latency, expected denial, overload and infrastructure
failure distributions separate while assessing the full attempted population.
Normal-load rejection and dropped work remain failures against the applicable
workload; rapid 401/429/503 responses cannot make the service appear fast. Reuse
P14-T008's existing accounting assertions and the retained load harness before
adding another generator.

For browser performance, retain root/subpath and cold/warm network/CPU conditions.
Measure public first-map render while private session startup is slow/unavailable,
login-to-editable state, expiry/revoke clearing, polling network bytes/main-thread
work, large permitted private responses and retained memory/listeners. The prior
browser measurement stays historical when Java composition changes its inputs.
Run affected client acceptance on the final exact build before claiming the
new integration meets browser targets.

Map each final report to all adopted thresholds and the nine original procedures
listed in the [performance requirement](../Requirement/PERFORMANCE-AND-CAPACITY.md).
The 20 dynamic-rps/200 logical-tile-rps/25-session small-pilot target is already
adopted; record actual feasible measured capacity without silently replacing it.
Source/host/operator prerequisites and the four-core/24GB/200GB shared envelope
remain explicit. Cost estimates need actual egress/storage and prices at the
chosen deployment, not a fixed per-request guess.
