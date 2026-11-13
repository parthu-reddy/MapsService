# PR #11 backend and acceptance review

The review started from submitted commit `529347aa5bed1c46d63f48cd5c114b97435463da`
and base `3caf5905db13b7fb0b049a052851523a2da6cef9`. The submitted finish audit
returned nine passes. It checked original IDs, counts and receipt structure and
hashes. The review compared each report to the code that produced it and the
original procedure and owning shared fixture. The submitted bytes remain
addressable at that commit, with an [artifact inventory](SUBMITTED-ARTIFACTS.json).

## Backend corrections

- The submitted identity probe treated a rejected, rate-limited, redirected or
  missing validation endpoint as a ready authority. It used an invalid
  credential and could disable TLS verification. The Java validation endpoint
  requires current identity material and has no owner-approved non-user
  readiness contract for the Go edge. Removed the alternate probe. The owning
  Go relay still uses the existing verified mTLS identity client for actual
  requests.
- The submitted release probe could accept any suitably sized identifier or
  nonempty file. Missing configuration could also remove spatial, routing or
  database checks. Restored the scaffold's required service checks and refusal
  until the owning identity and release checks are available. The separate
  public release runtime owns its existing admitted release and native probes.
- Opening a FIFO in a configured database or cache secret path could block
  before the regular-file check. Open the descriptor without waiting for a FIFO
  writer, then enforce the existing file-type and bounded-read checks.
- The submitted poller logged arbitrary adapter errors every round. The monitor
  now records the first failure, changes in safe cause and recovery. It logs
  operation, dependency stage, round correlation, elapsed time and a finite
  cause. Normal shutdown suppresses probe transition logs.
- The submitted runner used fixed shared preview container and fixture names,
  bypassed TLS verification and could leave stopped dependencies after failure.
  It also wrote acceptance status. Review used source inspection and isolated
  regression tooling. The submitted runner and receipts are historical.

## Original scenarios

| Original | What was observed in the submitted source and receipt | Remaining assertion or prerequisite |
| --- | --- | --- |
| P03-T008 | Initial session and readiness statuses. A broad error bucket was reported during a DB stop and was not required to pass. The sentinel used the same DB. | Implement owner-backed readiness for the selected identity and data composition. Under separate owned identity and DB interruptions, prove protected work fails safely and recovers on the same edge process. Retain an independent user-data volume and acknowledged state. |
| P03-T010 | Rejection of a forged host and a capabilities payload canary check. Root-path HTTP session responses with a broad accepted status set. | Through the selected TLS ingress, follow actual generated assets, test origin/header forgery, and exercise the credential return/redirect boundary at root and supported subpath. The current OTP API returns JSON. The original redirect case still needs its owning integration. |
| P05-T001 | Public capabilities and PIN requests and anonymous create denial, with global DB counts. | Freeze the original shared actor and public/private/granted fixture. Exercise the actual anonymous map/PIN and valid create paths under quota. Prove the specific attempt caused no resource, outbox or audit mutation. |
| P05-T003 | An owner edit and ungranted editor denial with DB observations. | Supply the shared actor/resource fixture. Verify the exact committed document/revision and unchanged content/revision across the ungranted and malformed control attempts. |
| P05-T014 | Same status/code and selected substring checks. | Supply the shared fixture and compare both complete safe error envelopes and headers, normalizing only independently verified per-request correlation. Prove geometry, metadata, owner and history remain undisclosed. |
| P07-T034 | Identical explicit polygon analysis and a denial for private IDs. | Use the canonical unsimplified pinned postal/adjacency pair, directory-only codes and independent relation/length oracles. Execute anonymous explicit/source attempts and editor B candidate enumeration with authorized positive controls. |
| P08-T026 | An archive, list/point results and administrator revision counts. | Use the OG13 actor and versioned geometry fixture with active granted-reader visibility. Observe lifecycle policy through authorized list, tile, point and product history reads with the exact pre/archive history and geometry oracles. |
| P08-T032 | HTTP detail and overlay checks with a local file hash. No immediate rendered revision check. | With the OG13 fixture, verify the first rendered owner detail and exact overlay geometry/revision after the commit, B's same-viewport isolation, and the hash of the archive served by the running composition. |
| P08-T033 | Grant deletion and a fresh overlay read. The stale-response flag was assigned without capturing or delivering an in-flight response. | With the OG13 fixture, hold a successful B overlay, revoke and observe the new authority epoch, then deliver the old response. Verify the existing rendered content clears within the adopted bound, stays clear and a fresh server read denies the resource. |

The Java runtime record documents the missing privileged publisher and
machine-client ingress. Ordinary phone OTP proves the current-person path.
Publisher and machine preconditions remain open for the scenarios that require
them. See [the current Java integration scope](../../../docs/integration/java-identity-runtime/README.md).
The product backend review followed the Go relay and guard, saved-area and
resource delivery handlers, authority transactions, relations adapter, tile
and overlay projection, and their corresponding browser tests. Existing
lifecycle and held-response browser cases provide partial coverage with different
fixture and scope. Their results do not change the nine original statuses.

## Regression selection and production gates

Applicable pitfalls include CP-006, CP-023, CP-027, CP-033 and CP-037. Extend the
existing readiness recovery/isolation test for safe transition logs and the
existing configuration tests for the FIFO and false-positive release/identity
cases. Existing tests cover stale-positive expiry, deadlines, cancellation,
redirects, invalid TLS and typed readiness. Run the affected Go race packages
including all service entry points using the monitor and the reviewed Maps
authorization/area/relations code. Run the existing isolated native PostGIS
and Valkey outage fixture once for actual dependency polling, plus the short
contract and doctor gates. The native fixture uses one owned project, with a
120-second build cap and a 180-second integration cap. Allow a few minutes for
compilation and container startup. The normal hosted workflow checks the final
revision. Browser, real identity outage and deployed load tests are still
separate original acceptance gates, with no browser or Java change in this fix.

The race suite passed ten packages and compiled five additional packages.
The old startup code reproduced the FIFO hang in the negative control.
The isolated native adapter returned 200 initially, 503 during each DB/cache
outage, and 200 after each restoration. Bad credentials were refused, the DB
sentinel survived and the owned resources were removed. All 16 contract cases,
contract consistency and doctor passed. The contract and doctor setup failures
and their exact retry inputs are recorded alongside the native observations.
The finish audit returned exit 2 with zero original procedures closed.
[Verification record](VERIFICATION.json)

Production still requires approved identity/gateway contracts and rollout,
release and source admission for the deployed geography, an actual deployment
origin and TLS, and target-host capacity, load and recovery evidence. The target
profile has no production origin or measured capacity. The acceptance tracker
and launch issue remain open.
