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
4. Give the agent: the hostname or address and port the edge should dial, the CA certificate (public) that signed the
   labouffe server certificate, the authority and audience strings, and the verification public key.

**Blocks:** real sign-in on maps.labouffe.in, `identity_reachable`, `identity_refuses_strangers`, `sign_in_shape`,
`no_standin`, and removing the stand-in. Phases 9 and 11 do not wait for it.
