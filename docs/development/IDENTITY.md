# Browser identity foundation (P05-W01)

**Plan amendment — 27 October 2026:** the [Java reuse plan](../implementation-plan/15-JAVA-IDENTITY-GATEWAY-REUSE.md) replaces the production-provider direction with the existing Java IdentityService/ApiGateway. This page describes the retained Go OIDC/Keycloak engineering implementation and its historical fixtures, not a requirement to deploy a second provider. Preserve secure cookie/session/CSRF behavior when adapting the Java flow; revised integration is unverified.

The Go edge uses `github.com/coreos/go-oidc/v3 v3.21.0` and
`golang.org/x/oauth2 v0.36.0`. The isolated provider is native-arm64 Keycloak
26.8.1 pinned by OCI manifest digest in `config/identity/toolchain.json`.
This is local engineering implementation. Production identity configuration,
resource grants, machine credentials, account revocation, disaster recovery
reconciliation and final security acceptance have separate owning work.

## Configuration

By default identity is disabled: public capabilities continue to work, and
`GET /api/v1/auth/session` reports `available:false`. Set
`MAPS_IDENTITY_CONFIG` to an operator-private JSON file with these fields:

- `issuer`: exact HTTPS issuer URL.
- `client_id`: registered confidential Authorization Code client.
- `client_secret_file`: private file holding the client secret; never a URL,
  browser field, command-line argument or checked-in credential.
- `public_origin`: exact external HTTPS origin with no path or trailing slash.
- `base_path`: `/` or a segment path such as `/maps-service/`.
- `key_policy_file`: operator-owned JSON containing `revoked_signing_keys` and
  `privileged_subjects` string arrays. It is read before login and each session
  read. Invalid/missing policy fails authentication closed. Replace atomically.
- `allow_loopback_provider_http`: false in deployment; explicit isolated tests
  can allow an HTTP provider on a literal loopback IP. The BFF still uses HTTPS.

Provider discovery initializes lazily with a five-second deadline and throttled
retry. A provider startup outage returns 503 only on identity paths; public
capabilities remain independently served. Invalid operator configuration still
fails process startup.

The registered redirect is exactly
`public_origin + base_path + api/v1/auth/callback`. The trusted proxy strips the
base before forwarding to the edge. Host, Forwarded headers, role queries,
callback values, matching emails and provider roles cannot select this origin,
link accounts or confer application permissions. Discovery, authorization,
token and JWKS endpoints must remain at the configured issuer's origin. The
issuer must advertise S256. Multi-origin provider setups need an explicit
reviewed endpoint allowlist before support is added.

The current implementation supports one edge process and a bounded in-memory
session store. A process restart invalidates all sessions and pending logins.
There is no implicit distributed or durable-session guarantee. Horizontal
serving and persisted sessions need a shared store and additional acceptance.
No access/refresh/ID token is retained after login, returned to the browser or
written to application storage. Provider SSO is separate: sign out invalidates
the BFF session; each subsequent login uses `prompt=login`.

## Protocol and limits

`POST /api/v1/auth/login` requires the configured Origin, no query/body, and
sets a fresh 256-bit browser-binding cookie. The server retains a hashed state,
hashed browser/session bindings, PKCE verifier and nonce for five minutes. A
new login replaces the outstanding transaction for that browser. A wrong-browser
callback cannot consume another browser's pending login; a matching browser's
callback consumes it before exchange. Missing, expired and duplicate callbacks
fail closed. Code exchange has a five-second deadline, and RS256 ID-token
verification checks exact issuer, audience/azp, nonce, opaque subject, expiry,
nbf and iat. The explicit clock-skew allowance is zero: exp is exclusive;
nbf and iat are inclusive. OAuth codes exist only transiently on the registered
callback URL. Successful redirects remove them to the exact clean app location.
Errors are generic and have no reflected protocol values. Auth responses use
no-store and no-referrer; ordinary Go telemetry does not capture URLs/headers.

Privileged subjects require both `pwd` and `otp` AMR values from successfully
completed provider authenticators. Merely configuring an OTP credential or
claiming a role is insufficient. The fixture uses Keycloak's actual password
and OTP execution references and built-in AMR mapper. New OTP enrollment and
provider recovery policy need their own production review; enrollment is not
silently treated as completed MFA. WebAuthn and other authentication strengths
are unsupported until an explicit contract/test is added.

Successful login creates a new random opaque cookie and invalidates the prior
session. A different verified subject cannot silently replace an authenticated
account. Absolute expiry is 15 minutes or ID-token expiry, whichever is first;
idle expiry is five minutes. There is no refresh-token flow or sliding absolute
extension. Every session read rechecks the operator signer-revocation policy.
Old/new provider keys may overlap; adding an old key ID to the policy invalidates
its existing sessions on their next read. Unknown keys are fetched only from
the configured issuer JWKS. No JWT-provided URL is followed.

Cookies use Secure, HttpOnly, SameSite=Lax, the configured base path, no Domain
and the `__Secure-` prefix. They never contain OIDC tokens. The session endpoint
returns an in-memory CSRF proof for logout. Logout requires the exact Origin
and session-bound X-CSRF-Token; captured/rotated/logged-out cookies cannot
reopen server access. Session limits are 1,024 active sessions and 256 pending
logins; expired entries are reclaimed and saturation returns a safe failure.
General rate/payload policies and resource authorization belong to W02–W05.

## Reusable validation

```sh
make identity-test
python3 scripts/e2e/identity.py
python3 scripts/e2e/identity.py --base /maps-service/
```

Prerequisites are the existing verified foundation Go/Node/Docker setup, the
pinned Keycloak image already pulled to the local Docker cache, and the locked
Playwright package/browser revisions installed by the foundation E2E setup. A
missing prerequisite is retained as failed setup; zero tests never count as a pass.

The native command uses a new capped provider and an actual HTTPS BFF with
controlled callbacks, real provider exchange, one-use codes, rejected PKCE,
nonce/state/account swaps, concurrent duplicate callbacks, session rotation,
MFA, real provider signing-key rotation/overlap and explicit key revocation.
Its controlled pending-transaction edits are native integration fault probes,
never rendered user journeys. Signed-token boundary tests use independent local
keys with the pinned verifier and remain labelled unit/contract evidence.

Each browser project owns separate viewer/publisher fixture subjects and OTP
secrets, so successful MFA in one project cannot consume another project's code.
Before its first OTP submission, the browser fixture waits at most 8.15 seconds
for a fresh step when less than eight seconds remain. It never retries a rejected
OTP or relaxes provider validation. Run browser inventories serially on the local host.

The browser suite reuses Playwright 1.64.1 and its pinned browser inventory
from `tests/e2e/package-lock.json`. It follows rendered Sign in, provider
password/OTP and Sign out controls, checks clean location, exact verified
identity, Secure/HttpOnly cookies and empty local/session storage. Five projects
cover three desktop engines and Android/iPhone emulation; emulation does not
prove physical-device behavior. TLS verification is disabled only for its owned
self-signed loopback fixture, not as production TLS evidence.

Runners own only their labelled provider, TLS proxy and edge. Keycloak uses at
most two CPUs, 768 MiB, 256 PIDs and loopback ports; setup/test deadlines are
bounded. Run records retain input/build/image/browser/artifact hashes and first
failures with no automatic retry. Raw browser failure traces can contain
synthetic cookies/form values: they are preserved in private `.tools/P05/`
run directories with recorded hashes. Ordinary reports are redacted; screenshots
and redacted network/console findings are reviewable under `evidence/P05/`.
Credentials exist only in private runtime fixtures and are never documentation.

## Reference contracts

- [OAuth security best current practice](https://www.rfc-editor.org/rfc/rfc9700.html)
  guides S256, exact redirect registration and browser transaction binding.
- [Pinned OIDC verifier source](https://github.com/coreos/go-oidc/blob/v3.21.0/oidc/verify.go)
  validates signed identity; application code additionally checks nonce and the
  stricter time/azp/MFA/session policy.
- [Keycloak authentication flows and AMR](https://www.keycloak.org/docs/latest/server_admin/index.html)
  documents references emitted only for successful authenticator executions.
- [Keycloak containers](https://www.keycloak.org/server/containers) documents
  the isolated imported-realm development container. It is not deployment proof.
