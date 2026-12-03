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

## Design in this repository

- `config/deploy/oracle-staging.json` gets an `identity` block (authority, host, port, certificate paths, read from
  the gitignored target). The edge adapter config is rendered from it.
- `stack.py verify` gains `identity_reachable` (mTLS handshake from the edge container) and `sign_in_shape` (an OTP
  request for a number the user names is accepted). A full sign-in through a real phone is a user observation.
