# PR #10 backend and acceptance review

Reviewed submitted head `3c7a6f0277b186cf6039094c6851872a918d3bfc`
against main `68e0675a089d1f16729c269a6cc324e0710912f4`.
Both submitted foundation checks passed. The finish validator accepted the
author's local files by shape and digest. An archive of the submitted commit
failed finish at the first missing manifest. The submitted runner and reports
remain available at their original commit and in the local review archive. The
committed hash inventory identifies the exact reviewed report and manifest bytes.

The runner addressed the shared preview project by fixed names, disabled TLS
verification, restarted the gateway to recover from its sign-in quota, and
stopped identity and PostgreSQL without unconditional restoration. Its receipt
commands supplied a `--scenario` argument even though the entry point ignored
it. The reviewed change removes that runner from the branch. Reusable browser
coverage extends the existing owned, verified-TLS overlay journey.

## Original-procedure review

| Original | What the submitted evidence covers | Remaining proof or implementation |
| --- | --- | --- |
| P03-T008 | A sentinel row survived in the affected database. The OTP request returned 403 and the database-outage mutation returned 401. The runner restarted the edge manually. | Use an independent sentinel volume. Begin with ready protected work, interrupt each dependency and observe typed failure and recovery on the same serving boundary. The Go edge readiness scaffold still supplies unavailable checks for identity and domain release. Readiness needs process-owned current identity, database and required release probes. |
| P03-T010 | The proxy rejected a forged Host. Capabilities and TileJSON omitted the injected hostname. A hostile-origin OTP request was refused. | Exercise the actual browser authentication return contract. Verify exact emitted origins, scheme and base path with both hostile and trusted inputs. Current Maps OTP uses JSON; the older OIDC redirect fixture covers a different transport. |
| P05-T001 | PIN and TileJSON returned 200. Anonymous area creation returned 401 and measured table counts stayed constant. | Verify the original shared actor/resource preconditions in an isolated project and retain the actual public map and request-correlated no-effect assertions. |
| P05-T003 | Editor A reached revision 2. B received 404. The SQL comparison covered revision and name. | Compare the entire persisted document, revision, and observable denial against an independent control. Verify the shared fixtures and retain cleanup. |
| P05-T014 | An ungranted and unknown ID returned 404 with the same error code and message. The report compared literal response IDs and recorded the responses as distinguishable. Its private-value canaries belonged to a different fixture in the all-nine run. | Compare the complete response after validating and normalising only request correlation. Derive canaries from the actual saved fixture and check all private fields and relevant headers. |
| P06-T013 | The hostile preflight/GET returned 405/403. The positive control checked the length of a GeoJSON body. | The original requires the pinned archive/style, two real actors, decoded feature identities, and independent rendered proof. The reviewed browser change supplies those controls through the existing P06-T018 journey. |
| P06-T020 | Two sequential POI queries returned the same feature. The runner observed no cache key, decoded MVT or concurrency. | The current product applies presentation filters in MapLibre. The immutable public tile path rejects filter queries. Resolve the server-filtered cache contract against the owning plan before adding a backend. Observe concurrent equivalent and distinct keys and decoded IDs at the actual serving boundary. |
| P07-T034 | Anonymous private-selection returned 401. B's private and random IDs returned 404. The owner response contained a results key. | Exercise the explicit and source selectors and directory-only negatives. Pin the postal and adjacency releases and compare actual topology/length to the independent oracle. The current guarded private selector resolves geometry only after checking current approval and resource grants in the transaction. |
| P09-T029 | The legacy calculate route rejected an arbitrary query with 400. Five sequential capabilities calls all returned 200. The coordinate canary never entered the request. Only short unchecked Docker log tails were scanned. | Drive valid directions through actual ingress and native workers to get observed 429/backpressure. The current Java Gateway treats directions as public and strips credentials. The existing Go heavy-operation limiter is opt-in and unmounted. Establish the versioned editor/scoped contract and mount its actual admission path. Capture correlated errors, logs, spans and metric labels under the frozen policy. |

## Backend changes and coverage selection

The Go Java-backed private guard now refuses a supplied foreign, null, or
duplicate Origin before querying current identity or calling the domain.
Requests without Origin retain the existing read path. Mutations still require
the exact Origin and CSRF proof. Overlay responses preserve the Origin variance
along with Cookie and Authorization. Native routing worker contention retains
the fixed `ROUTING_BUSY` class in bounded telemetry.

CP-001, CP-002, CP-006, CP-014, CP-018, CP-023, CP-026, CP-033 and CP-037 apply.
The existing Go area transport test covers current mTLS identity, spoofed
authority, denial, and valid/invalid mutations. It is extended to assert both
no identity call and no private handler call for invalid read origins. The
existing live overlay test shares its pinned MVT, actual editor/viewer sessions
and independent MapLibre client with the CORS checks. Select the impacted live
overlay and boundary journeys on the rebuilt edge and run the foundation
gates once. The other submitted rows remain open pending their recorded
product assertions. Keep Issue #6 open.

## Verified disposition

P06-T013 passed in the isolated Java-backed browser composition. The expected
archive IDs matched the decoded MVT, the same private resource rendered only
for the permitted actor, and the gateway returned 405/403 for hostile preflight
and credentialed read without CORS permission or a private body. The trusted
read returned the exact feature, and the public tile remained an independent,
non-credentialed representation. The named Go guard regression observed 200
before the fix and 403 afterward without a call to current authority.
[Canonical receipt](../../../evidence/P06/scenarios/P06-T013/manifest.json).

The P11-T007 browser cell passed after recording the actual browser response
status and rendered result and reading the exact requested URL separately.
Both earlier Chromium inspector-capture failures remain recorded. The
overlay case also encountered an intermittent 503 during an earlier replay.
The verification record identifies the selected cells, safe service
diagnostics, toolchain and artifact hashes, and clean fixture teardown.

The finish validator returned exit 2 with one original pass and eight open
targets. The verification is specific to the pinned local fixture. Deployment
and production readiness remain open.

The final Chromium run passed both selected cells, covering P06-T013 and
revalidating the existing P06-T018 and P06-T027/T028/T029 behavior. It retained
one correlated edge 503 at the Java validation transport stage on a canceled
request. That request is distinct from the earlier uncorrelated overlay 503.
The exact earlier cause remains unknown. The retry closed all owned containers,
networks and writable volumes. Earlier accepted receipts still bind their
original source bytes, which can be recovered at the recorded baseline commit.
