# Phase 10 — Sign-in with labouffe.in accounts

**Goal (decision 1):** Maps users sign in with their labouffe.in accounts and real SMS OTP. The Maps edge calls the
Food Delivery IdentityService on the labouffe server over mutual TLS on port 8446, as `docs/deployment/REVERSE-PROXY.md`
specifies. Nothing else crosses servers.

**Replaces:** the co-located stand-in (`deploy/compose.local-identity.json`: IdentityService, its PostgreSQL and Redis)
in production. The stand-in stays only for local development, through `scripts/dev/local_identity_stack.py`.
`stack.py otp` (which reads synthetic codes from the stand-in's Redis) is not available against production.

## Prerequisites outside this repository

1. The Maps-required Java changes are merged (`gh pr view`, 3 Dec 2026: IdentityService #4 on 23 Nov, ApiGateway #3 on
   23 Nov, ApiGateway #4 on 1 Dec); releasing them to labouffe through the Food Delivery pipeline is H10a:
   [IdentityService PR #4](https://github.com/parthu-reddy/IdentityService/pull/4),
   [ApiGateway PR #3](https://github.com/parthu-reddy/ApiGateway/pull/3) and
   [ApiGateway PR #4](https://github.com/parthu-reddy/ApiGateway/pull/4). Merging to default branches follows its
   existing authority (the user, after the Java review). Deploying to labouffe uses `Deployment/publish.sh` and
   `deploy.sh`.
2. The labouffe IdentityService exposes its Maps mTLS listener on 8446. The labouffe VM's OCI ingress admits 8446
   **only** from the Maps server's address.
3. Trust is exchanged: IdentityService trusts the Maps edge's client certificate (SPIFFE URI as in the integration
   handoff), and the edge trusts IdentityService's server certificate.

## Design in this repository (built 7 December 2026)

- `config/deploy/oracle-staging.json` has an `identity` block: `url` (`https://140.245.234.137:8446`), `authority`,
  `audience`, `allowed_peer`, `ca_file` (`deploy/identity/labouffe-maps-identity-ca.crt`, copied from labouffe's public
  material) with its `ca_sha256`, and the labouffe `signing_key_id` / `verify_key_sha256` for provenance. Nothing in Maps
  reads the verification key: the edge asks labouffe and compares authority and audience (`internal/identity/java_client.go`).
- `stack.identity()` refuses a CA copy whose SHA-256 differs and a URL with a path, user or no port. `adapter()` renders
  the edge's `java-adapter.json` from the block; `configure` sends the CA as `private/identity-ca.pem` (a managed file),
  and `install-secrets.sh` copies it to the edge. The gateway has no identity setting (compose `gateway` environment).
- The stand-in is gone from the server path: `operate.COMPOSE_FILES` is production + cloudflare; `up` no longer starts or
  re-passwords an identity database; `vault_secrets.sh` no longer fetches the identity DB, HMAC or auction secrets;
  `internal_ca.sh` no longer issues identity-server, its stores, a signing key, or `identity-ca.pem`; `host_setup.py` no
  longer installs Java (keytool was only for the stand-in's trust store); `stack.py otp` is removed. The overlay and
  `install-secrets.sh`'s `/identity` block remain for `scripts/dev/local_identity_stack.py` only. The `identity` and
  `redis` pins keep publishing (the local stack runs the redis pin) but have no server compose variable.
- `stack.py verify`, `deploy` and `reboot-check` run `identity_reachable`, `identity_refuses_strangers` and `no_standin`
  (`identity_verify`). The probe runs OpenSSL in the edge container's network namespace (`nsenter -n`) with the edge's own
  files, and sends one HTTP request, because TLS 1.3 refuses a missing client certificate only after the handshake.
  `app_sign_in` asks the app, as the page does, whether somebody is signed in. It needs no phone number and sends no SMS.
- `stack.py reconcile [--apply]` reports `no_standin` and removes the stand-in's containers, then its volumes and private
  files (`STANDIN_*`), after `deploy` has removed the overlay from the compose list.
