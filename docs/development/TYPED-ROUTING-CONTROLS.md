# Typed routing controls

`internal/routingcontrols` is an unmounted Go domain adapter. Use
`make typed-routing-controls-test` for owned, capped PostGIS/native-engine
validation. Default edge/spatial/routing binaries expose no control writes.

Proposals are strict typed rules, separate from arbitrary metadata. Only three
kinds are supported: truck height (0.1–10 metres), simple polygon exclusions
(4–65 closed-ring vertices), and directed road-section preferences (factor
0.1–100, at most 128 spans). Bodies are bounded at 65,536 bytes, with duplicate
and unknown keys rejected. Exact decimal bounds are checked before float
conversion. Point scopes and unproved partial-edge capabilities fail closed.

Rules bind one graph, profile release, mode and explicit `[from,until)` UTC
interval. Timestamps require an offset, years 2000–2200 and microsecond precision, matching
PostgreSQL storage. Compilation selects all currently approved rules for the
mode; callers cannot omit a required rule. At most sixteen overlapping rules
are approved. Known conflicting vehicle/overlapping edge rules are refused at
approval. Unknown hard restrictions or incompatible graphs block compilation.
Polygon exclusions compose; excluding all legal corridors yields the engine's
explicit no-route outcome, with its pinned policy retained by the consumer.

Editors propose/revise private drafts through current routing authority. A
separate current MFA publisher with read/publish permission must approve the
exact current revision. Self approval, forged proposal approval fields and stale
approvals fail. Editing an approved rule withdraws its prior approval and creates
a new private draft. Approval and withdrawal append immutable records and commit
one redacted audit/outbox identity with durable actor/command retry receipts.
The routing role cannot update/delete revision history or elevate actor roles.

Compilation holds the shared policy epoch lock while querying current publisher
and publication/grant state, validating current road selection heads, and pinning
one payload. Mutations serialize through that epoch. Every instance rereads this
state; there is no stale compiled-policy decision cache. New requests observe a
completed withdrawal. Accepted in-flight work retains immutable labelled bytes.
Validity uses the explicit departure instant, including future departures;
approval/withdrawal uses current request acceptance. There are no per-edge
arrival-time activation or expiry semantics. Consumers use `Accepted.CacheKey`
and `RouteCacheKey` with complete canonical route and visibility inputs.

Compilation has a two-second context budget, bounded SQL/lock waits and returned
leases. Native preference guards check current mode access and vehicle height,
including initial correlated edges, before dispatch. Unknown restrictions and
unsupported required controls remain errors; factors cannot override hard laws.
Configured capability/restriction evidence is trusted engine input, never a
browser supplied capability assertion.

The owned bridge in `experiments/P02/routing/cmd/policy-probe` translates the
actual application-compiled payload to the pinned native protobuf schema. It
retains exact payload hashes, requests/responses, current restriction observations
and independent corridor oracles. Its small straight-edge catalogue is explicitly
reviewed fixture evidence. This does not supply a general engine-catalog importer,
a mounted product route/cache adapter, authenticated approval UI, distributed
cache/deployment/recovery admission, actual source/India/device acceptance or
production readiness. Full original OG23 scenario outcomes remain pending.

The unmounted `CandidateHandler` delegates POST proposals, PUT revisions and
POST approve/withdraw commands to the same transactional store. Its trusted
in-process principal resolver is supplied by the eventual host. It does not
parse identity from headers or JSON. Updates require a strong
`"control:<resource UUID>:<revision>"` If-Match and every command requires a
16–128 character idempotency key. Decision bodies are empty JSON objects capped
at 4 KiB; rule bodies retain the 64 KiB wire/expanded bound and exact decoder.
Missing/stale preconditions return 428/412; approval conflicts return
409 `CONTROL_CONFLICT`. Finite coefficients outside the supported range return
422; non-JSON NaN/infinity return 400. No clamping is applied. Dependency failures
emit a safe correlated `routing_control_mutation` diagnostic. Default binaries
still leave this candidate unmounted pending Java integration.
