# OG29 — Detailed validation

**Execution status:** not run. All outcomes are expected future assertions.

## Shared fixture and evidence requirements

Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.

## Work-package acceptance

| Work ID | Required result | Execution |
|---|---|---|
| P15-W01 | No unresolved mandatory critical/high security issue; exceptions explicitly owned | Not run |

## Primary scenario index

| Case | Category | Participating work |
|---|---|---|
| [P15-T002](#p15-t002) — Threat model and dependency supply chain gate | security | P15-W01 |
| [P15-T003](#p15-t003) — Invalid issuer audience key and expired session rejection | security | P15-W01 |
| [P15-T004](#p15-t004) — Cookie CSRF CORS logout and session fixation | security | P15-W01 |
| [P15-T005](#p15-t005) — Private resource path matrix includes every derivative | security | P15-W01, P15-W04 |
| [P15-T006](#p15-t006) — Injection stored content archive and URL import attacks | security | P15-W01 |
| [P15-T007](#p15-t007) — Public tile and private source direct-access boundary | security | P15-W01 |
| [P15-T008](#p15-t008) — Telemetry secrets and location retention audit | security | P15-W01, P15-W04 |
| [P15-T024](#p15-t024) — Independent client hosting and machine credential lifecycle | compatibility | P15-W01, P15-W05 |
| [XC-T001](#xc-t001) — Revoked private overlay with warm shared URL | security | P05-W05, P06-W05, P15-W01 |
| [XC-T011](#xc-t011) — Compressed request crosses uncompressed limit | security | P05-W04, P08-W06, P15-W01 |
| [XC-T013](#xc-t013) — Reverse proxy host and forwarded header poisoning | security | P03-W03, P06-W02, P15-W01 |
| [XC-T021](#xc-t021) — Queued job outlives the editor grant | security | P05-W05, P10-W06, P12-W04, P15-W01 |
| [XC-T022](#xc-t022) — Malicious custom data across every representation | security | P10-W03, P10-W05, P11-W02, P15-W01 |

## Reproducible procedures

<a id="p15-t002"></a>
### P15-T002 — Threat model and dependency supply chain gate

**Status:** passed on staging, run 20261212T025235Z ([receipt](../../../evidence/P15/P15-T002/manifest.json)). **Category:** security. **Stable milestone:** P15. **Work:** P15-W01. **Coverage:** R23, U46.

**Independent continuation, 1 November 2026:** non-Java dependency/SDK fixes,
current advisory inventories, eight unchanged input-surface boundaries and the
fail-closed launch gate are verified. The complete original remains unfinished:
seventh image SBOM, native-image critical/high remediation/applicability and final
licence/support/architecture/combined Java trust proof are pending. Evidence:
`evidence/acceptance/supply-chain/20261101T115457.815110Z/original-criteria-review.json`.
No acceptance-count increase is claimed.

**Preconditions**

- Pinned images/toolchains/dependency SBOM and exposed data-flow inventory exist.

**Procedure**

1. Review vulnerability/licence/support status and authenticated/private/public trust boundaries.

**Observable pass assertions**

- Mandatory unresolved critical/high security issues block launch unless explicitly owned under adopted exception policy.
- Production images are immutable digests with tested architecture support; no floating latest tag is accepted.

**Planned evidence**

- `Planned: evidence/P15/P15-T002/manifest.json`
- `Planned: evidence/P15/P15-T002/security-supply-chain-dossier.json`

<a id="p15-t003"></a>
### P15-T003 — Invalid issuer audience key and expired session rejection

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/P15-T003/next-java-combined-runtime/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P15-W01. **Coverage:** R14, R23, U29, U30, U49.

**Preconditions**

- Valid and forged JWT/cookie sessions, rotated keys and revoked users are available.

**Procedure**

1. Exercise every protected API/tile/search/history/export/job path with invalid issuer/audience/signature/expiry and stale keys.

**Observable pass assertions**

- No protected data/mutation succeeds under invalid identity; errors avoid private-resource existence leakage.
- Key rotation follows overlap/revocation policy without granting fallback anonymous privileges.

**Planned evidence**

- `Planned: evidence/P15/P15-T003/manifest.json`
- `Planned: evidence/P15/P15-T003/identity-token-matrix.json`

<a id="p15-t004"></a>
### P15-T004 — Cookie CSRF CORS logout and session fixation

**Status:** passed in the owned local Chromium/Java/Go fixture. [Original procedure evidence](../../../evidence/P15/P15-T004/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P15-W01. **Coverage:** R14, R23, U29, U30, U49.

**Preconditions**

- Trusted/untrusted origins and cookie/session lifecycle policy exist.

**Procedure**

1. Attempt cross-origin mutation, credentialed preflight abuse, fixed session reuse and post-logout replay.

**Observable pass assertions**

- Unauthorised origins/CSRF cannot mutate content; correct CORS credentials policy is applied.
- Logout/revocation invalidates applicable new access and session fixation attempt cannot acquire editor permissions.

**Planned evidence**

- `Planned: evidence/P15/P15-T004/manifest.json`
- `Planned: evidence/P15/P15-T004/browser-session-security.json`

<a id="p15-t005"></a>
### P15-T005 — Private resource path matrix includes every derivative

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/P15-T005/p15-t005-derivatives/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P15-W01, P15-W04. **Coverage:** R14, R19, R20, R29, U29, U30, U38, U49, U50.

**Preconditions**

- Actor×operation×visibility matrix covers direct/list/tile/search/export/history/route/rebinding/jobs.

**Procedure**

1. Enumerate IDs and change tenant/resource context for all actor types.

**Observable pass assertions**

- Resource grants govern every derivative, not just frontend or resource detail page.
- No private attribute, geometry, existence count, job result or withdrawn note leaks in public responses/cache.

**Planned evidence**

- `Planned: evidence/P15/P15-T005/manifest.json`
- `Planned: evidence/P15/P15-T005/end-to-end-authz-matrix.json`

<a id="p15-t006"></a>
### P15-T006 — Injection stored content archive and URL import attacks

**Status:** passed within the declared fixture/browser procedure; [reviewed evidence](../../../evidence/P15/scenarios/P15-T006/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P15-W01. **Coverage:** R14, R20, R23, U28, U29, U50.

**Preconditions**

- Enabled inputs and optional import/archive/upload features are inventoried.

**Procedure**

1. Test query/JSON injection, stored XSS, path traversal, compression bombs and SSRF only where corresponding capability exists.

**Observable pass assertions**

- Inputs remain bounded data and cannot execute code/SQL, escape paths or reach internal network.
- Disabled attachments/URL fetch stay unavailable; enabled capability has its own complete access/size/type/scan gates.

**Planned evidence**

- `Planned: evidence/P15/P15-T006/manifest.json`
- `Planned: evidence/P15/P15-T006/input-attack-report.json`

<a id="p15-t007"></a>
### P15-T007 — Public tile and private source direct-access boundary

**Status:** passed on staging, run 20261211T150441Z ([receipt](../../../evidence/P15/P15-T007/manifest.json)). **Category:** security. **Stable milestone:** P15. **Work:** P15-W01. **Coverage:** R01, R14, R23, R33, U01, U05, U30, U46.

**Preconditions**

- Ingress/network/service DB grants and Martin public sources are deployed to staging.

**Procedure**

1. Attempt direct database/cache/engine/private Martin-source access and catalogue enumeration from public network.

**Observable pass assertions**

- Only documented public interfaces are reachable and public read role cannot access private tables.
- Hidden internal service URLs or role query parameters cannot bypass first-party ACLs.

**Planned evidence**

- `Planned: evidence/P15/P15-T007/manifest.json`
- `Planned: evidence/P15/P15-T007/network-boundary-report.json`

<a id="p15-t008"></a>
### P15-T008 — Telemetry secrets and location retention audit

**Status:** planned / not run. **Category:** security. **Stable milestone:** P15. **Work:** P15-W01, P15-W04. **Coverage:** R20, R24, R28, U28, U34, U50.

**Preconditions**

- Production log/trace/metric retention/access policy is adopted.

**Procedure**

1. Exercise private routes/addresses/metadata and induced errors; inspect normal telemetry and export.

**Observable pass assertions**

- Tokens, raw private coordinates/traces, addresses and arbitrary metadata are redacted from ordinary output.
- Metric labels are bounded/non-sensitive; retained diagnostic exceptions follow explicit access/expiry policy.

**Planned evidence**

- `Planned: evidence/P15/P15-T008/manifest.json`
- `Planned: evidence/P15/P15-T008/privacy-telemetry-audit.json`

<a id="p15-t024"></a>
### P15-T024 — Independent client hosting and machine credential lifecycle

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/P15-T024/release-admin/manifest.json). **Category:** compatibility. **Stable milestone:** P15. **Work:** P15-W01, P15-W05. **Coverage:** R01, R23, R33, U01, U05, U46.

**Preconditions**

- Independent second-origin client, public map URLs and scoped machine credentials if offered exist.

**Procedure**

1. Render style/TileJSON/XYZ/glyph/sprite/range assets; rotate/revoke scoped credentials and try excess quota.

**Observable pass assertions**

- Hosting works without app-internal state with correct MIME/CORS/encoding/cache/206/304.
- Revoked/scoped client cannot access forbidden private/resource endpoints or exceed limits.

**Planned evidence**

- `Planned: evidence/P15/P15-T024/manifest.json`
- `Planned: evidence/P15/P15-T024/independent-host-client-dossier.json`

<a id="xc-t001"></a>
### XC-T001 — Revoked private overlay with warm shared URL

**Status:** passed in the owned local fixture. [Original procedure evidence](../../../evidence/P15/scenarios/XC-T001/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P05-W05, P06-W05, P15-W01. **Coverage:** R14, R15, R33, U29, U30, U31.

**Preconditions**

- Warm editor A private overlay on two serving replicas, then revoke access and retain stale browser/cache context.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Request the same tile/API/export URL as A and editor B after revocation.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Every new server response checks current grants; no shared cache or replica returns private geometry/attributes.
- Public basemap remains usable and the client clears private sources within the adopted refresh bound.

**Planned evidence**

- `evidence/P15/scenarios/XC-T001/manifest.json`
- `evidence/P15/scenarios/XC-T001/cross-service-trace.json`

<a id="xc-t011"></a>
### XC-T011 — Compressed request crosses uncompressed limit

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/XC-T011/compressed-bodies/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P05-W04, P08-W06, P15-W01. **Coverage:** R13, R14, R22, U25, U28, U44.

**Preconditions**

- Prepare a small compressed body that expands beyond the configured uncompressed request budget.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Submit it through ingress and directly through the permitted service path in an isolated test environment.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- The enforced limit returns 413 PAYLOAD_TOO_LARGE before unbounded parsing/geometry work on every exposed path.
- No partial mutation, outbox effect or worker memory growth persists.

**Planned evidence**

- `evidence/P15/scenarios/XC-T011/manifest.json`
- `evidence/P15/scenarios/XC-T011/cross-service-trace.json`

<a id="xc-t013"></a>
### XC-T013 — Reverse proxy host and forwarded header poisoning

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/XC-T013/next-java-combined-runtime/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P03-W03, P06-W02, P15-W01. **Coverage:** R14, R23, R33, U01, U29.

**Preconditions**

- Use the deployed proxy/base-path fixture and requests with attacker-controlled Host/forwarded headers.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Fetch style/TileJSON/auth redirects and make a protected cookie mutation.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Only trusted proxy configuration determines external URLs/origins; no attacker host/token redirect or CSRF bypass.
- Asset URLs and CORS continue to match the documented public/private integration contract.

**Planned evidence**

- `evidence/P15/scenarios/XC-T013/manifest.json`
- `evidence/P15/scenarios/XC-T013/cross-service-trace.json`

<a id="xc-t021"></a>
### XC-T021 — Queued job outlives the editor grant

**Status:** original acceptance passed on the owned Java/Go composition. [Evidence](../../../evidence/P15/scenarios/XC-T021/pr-22-review/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P05-W05, P10-W06, P12-W04, P15-W01. **Coverage:** R14, R20, R36, U28, U29, U30.

**Preconditions**

- Queue a metadata/export/publication job while allowed, then revoke its authorising grant before execution/result retrieval.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. Run worker and request the job result through ID/list/download paths.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Execution/result access follows the declared current permission policy; no stale queued permission publishes or leaks data.
- Audit identifies actor/job/revision without logging sensitive metadata.

**Planned evidence**

- `evidence/P15/scenarios/XC-T021/manifest.json`
- `evidence/P15/scenarios/XC-T021/cross-service-trace.json`

<a id="xc-t022"></a>
### XC-T022 — Malicious custom data across every representation

**Status:** passed in the owned composed fixture. [Original procedure evidence](../../../evidence/P15/scenarios/XC-T022/manifest.json). **Category:** security. **Stable milestone:** P15. **Work:** P10-W03, P10-W05, P11-W02, P15-W01. **Coverage:** R14, R20, R28, R33, U28, U30, U50.

**Preconditions**

- Save Unicode/prototype-like keys, script/HTML-looking strings and unsafe URL schemes as allowed plain text or rejected typed URLs.
- Actual involved services/test commands and independent fixture oracles must exist; unavailable mandatory prerequisites are blocked, not passed.

**Procedure**

1. View map popup, route panel, search, export and independent client projections.
2. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.

**Observable pass assertions**

- Custom content remains inert/escaped and server projections respect ACL; no arbitrary fetch, HTML execution, query injection or engine option forwarding.
- Values are preserved or rejected by declared type rules without covert construction-specific coercion.

**Planned evidence**

- `evidence/P15/scenarios/XC-T022/manifest.json`
- `evidence/P15/scenarios/XC-T022/cross-service-trace.json`

## Participating procedures owned elsewhere


## Exit decision

Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.

**Selective inventory completion,1November2026:** default Syft catalogue completes exact Planetiler OCI in4.286s/279packages; freshGrype scan records49highmatches. All12subjects now complete under explicit exact-current composite. Launch remainsblocked; original final licence/support/architecture and Java review unfinished. See completed-inventory/report.json in current supply-chain evidence.
