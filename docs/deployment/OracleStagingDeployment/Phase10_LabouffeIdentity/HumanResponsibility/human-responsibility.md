# Phase 10 — human responsibility

## H10a — A Maps IdentityService instance on labouffe, 8446 ingress, and trust exchange

Checked 3 December 2026, from source and GitHub rather than the earlier summary (CP-037):

- **Java PRs: merged.** IdentityService PR #4 (merged 23 Nov), ApiGateway PR #3 (23 Nov) and PR #4 (1 Dec). Maps
  already runs ApiGateway main `7a127e66` and IdentityService main `4754998` from its own OCIR (`deploy/java-integration.json`).
- **labouffe does not run a Maps identity instance.** Food Delivery `Deployment` main `b066ead` has no service with
  `SPRING_PROFILES_ACTIVE` including `maps` and nothing on 8446 (`git grep 8446 origin/main` is empty).
  IdentityService `application-maps.yml` describes the Maps listener as an *isolated instance* of the authority that
  shares the account and session stores, so it is a second container on labouffe, not a setting on the existing one.

Settings that instance needs, read from IdentityService main `4754998` (`application-maps.yml`,
`MapsPeerAuthenticator.java`), not from PR text:

| Setting | Value for Maps |
|---|---|
| `server.port` | `MAPS_IDENTITY_PORT`, default 8446; TLS 1.3/1.2, `client-auth: need` |
| `MAPS_IDENTITY_ALLOWED_PEERS` | `spiffe://maps.local/edge` (URI SAN of the Maps edge client certificate, EKU clientAuth) |
| `MAPS_IDENTITY_TLS_TRUST_STORE` | PKCS12 holding the **Maps VM CA** certificate (`/opt/maps/runtime/private/ca.pem`, public, valid to 2036) |
| `MAPS_IDENTITY_TLS_KEY_STORE` | labouffe server certificate whose SAN is the hostname the Maps edge dials; its CA certificate is given to Maps |
| `MAPS_IDENTITY_AUTHORITY`, `MAPS_IDENTITY_AUDIENCE` | labouffe's chosen values; Maps' gateway and edge must use the same |
| `MAPS_IDENTITY_SIGNING_KEY_ID`, `..._SIGNING_KEY_FILE`, `..._VERIFY_KEY_FILE` | a **new** keypair; never `Deployment/certs/private.pem` (tracked in Git, see PRODUCTION-STANDARDS-GAP) |
| management | `127.0.0.1:9086`, plain HTTP, for its own health check only |

Steps (yours, on labouffe and in its OCI account):

1. **Decide** whether the agent may change the labouffe `Deployment` repository to add this `identity-maps` service
   (it is a separate repository, so the agent asks first and has not touched it). If you prefer to do it, use the table
   above.
2. Deploy it with the usual `publish.sh` / `deploy.sh` flow.
3. Add OCI ingress TCP 8446 on the labouffe VM with source **only** the Maps server's public address `/32`.
   Automated (7 December 2026): run Deployment `OracleDeployment/examples/oci_allow_maps_identity_ingress.py` in OCI
   Cloud Shell with `--listener sign-in` (it prints the plan; add `--run` to change OCI; defaults: labouffe VM `<labouffe-server-address>`, Maps server `<maps-server-address>/32`). See
   Deployment `OracleDeployment/oci-vault-and-cloudflare-ingress-setup.md` §4a.
4. Give the agent: the hostname or address and port the edge should dial, the CA certificate (public) that signed the
   labouffe server certificate, the authority and audience strings, and the verification public key.

**Blocks:** real sign-in on maps.labouffe.in, `identity_reachable`, `identity_refuses_strangers`, `sign_in_shape`,
`no_standin`, and removing the stand-in. Phases 9 and 11 do not wait for it.

## Status on 7 December 2026 (agent, after the listener went live)

Done: the identity-maps listener runs on labouffe (Deployment PRs #1, #2), the public material is in this repository
(`deploy/identity/labouffe-maps-identity-ca.crt`, SHA-256 `04d7ad7d…1ad5`, and the `identity` block of
`config/deploy/oracle-staging.json`), and the Maps code no longer runs the stand-in on the server (see `../plan.md`).
Nothing is deployed yet.

**Remaining, yours — H10b: open 8446 on labouffe for the Maps server only.**
In the labouffe OCI tenancy, add an ingress rule to the security list or NSG of the labouffe VM: TCP, destination port
8446, source `<maps-server-address>/32`, stateful. Nothing else. Then tell the agent. On 7 December 2026 a TCP connect from the
Maps VM to `<labouffe-server-address>:8446` still timed out (`timeout 6 bash -c '</dev/tcp/<labouffe-server-address>/8446'`, rc 124).
Blocks: the deploy, `identity_reachable`, `identity_refuses_strangers`, `no_standin`, and sign-in on maps.labouffe.in.
After it opens the agent runs `ship.py`, `reconcile --apply` and `verify` (no further input needed).

**H10c — `sign_in_shape` (optional, needs you):** a ten-digit phone number of yours for one OTP request
(`stack.py verify --phone N`; a real SMS arrives; the number is never logged or stored). Then sign in yourself on
`https://maps.labouffe.in` with your labouffe account (the user observation in the checklist).

**Standing coordination (no action now):** labouffe trusts the Maps VM CA (`maps-internal-ca`, valid to 2036) and the
edge certificate's URI `spiffe://maps.local/edge`. `internal_ca.sh` reissues the edge leaf yearly under the same CA, which
needs nothing. If that CA is ever rotated (it is missing, its key no longer matches, or it nears expiry), labouffe must
trust the new CA certificate first (`maps_identity.py --peer-ca`), or every sign-in fails. If labouffe rotates its server
CA, the new public `identity-ca.pem` replaces `deploy/identity/labouffe-maps-identity-ca.crt` and its `ca_sha256`.

**Optional cleanup in the Maps OCI Vault:** `maps-identity-db-password`, `maps-hmac-secret` and `maps-auction-secret` are
no longer read by anything; schedule their deletion if you want them gone (the agent does not delete Vault secrets).

Addresses are not written here: `<maps-server-address>` is `host` in the git-ignored `.tools/deploy/oracle-staging/target.json`, and
`<labouffe-server-address>` is in `config/deploy/oracle-staging.json`.
