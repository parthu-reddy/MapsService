# Production at maps.labouffe.in — gap against the Food Delivery deployment standards (1 December 2026)

On 1 December the user asked for a production-ready deployment at `maps.labouffe.in`. The record is a Cloudflare A
record to the Maps server, **proxied**, in the `labouffe.in` zone, with SSL mode **Full (strict)**. The user also asked
that the deployment follow the standards their other projects use. Those standards were read from source, not from
memory:

- `Food Delivery.nosync/CodingPracticesAcrossAllServices` at `e3cd4bb`: `13_BuildAndDeploy/deployment-environment.md`
  and `build-and-ci.md`.
- `Food Delivery.nosync/Deployment` at `b066ead`: `OracleDeployment/` (setup guide, `ORACLE_CONFIG.md`,
  `fetch_secrets_from_vault.sh`), `nginx-ssl.conf`, `check_published_ports.py`, `pins.py`, `deploy.sh`, `reconcile.sh`,
  and `certs/labouffe.crt`, inspected with `openssl x509`.

Phases 1–5 were planned before those standards were read. This table states, for each area, where they differ.

| Area | Food Delivery standard (verified in source) | Maps deployment today | Required change |
|---|---|---|---|
| Image build | Only through authorised GitHub workflows (`workflow_dispatch`); no local Docker build or push for deployment images (owner policy 2026-10-04) | Built on the Mac with `local_identity_stack.py` builders and sent with a chunked `docker save` (Phase 3) | Workflows in MapsService and the Java branches build `linux/arm64` images and push them to OCIR |
| Image identity | OCIR, tag = git sha **and** pushed digest (`<SVC>_TAG`, `<SVC>_DIGEST`), read by `pins.py`; a pin without a digest is refused | Local image IDs in a manifest | Pin files with tag and digest; compose pulls `image:tag@digest` |
| Pull credential | The VM holds a pull-only auth token; a push from the VM is refused by IAM | No registry | Pull-only token on the Maps VM (registry choice: decision D2) |
| Secrets | OCI Vault + instance principals. Plaintext only on the VM in a mode-600 file; nothing on a laptop | Generated on the Mac in `.tools/deploy/oracle-staging/private` (CA key included) and copied over SSH | Vault in the Maps account. Internal mTLS CA and leaf certificates generated on the VM; the CA key never leaves it |
| Public ingress | Cloudflare-proxied hostname; Full (strict) with a **Cloudflare Origin CA** certificate (`labouffe.crt`: SAN `*.labouffe.in, labouffe.in`, valid to 2041) | SSH tunnel to `localhost:9443`; Caddy's internal CA | Caddy serves a Cloudflare Origin CA certificate for `maps.labouffe.in`. OCI ingress 443 (and 80, see below) admits only Cloudflare's published ranges |
| Port exposure | Only the edge is public; `check_published_ports.py` refuses any other binding beyond loopback | `exposure` check in `stack.py verify` | Keep, and add the same refusal at deploy time |
| Deploy correctness | "Healthy is not deployed": `deploy.sh` checks each container runs the pinned digest; rollback to the previous pin; `reconcile.sh`; `DEPLOY_LOG.md` | Idempotent `up`, a restart of exactly the services whose inputs changed (`service_inputs.py`) | Add the running-digest check, pin history with rollback, reconcile and a deploy log |
| Resource limits | Every service declares `mem_limit` (after 27 unbounded JVMs drove load past 120) | Compose limits exist in `compose.production.json` | Assert that every service has one |
| Verification | Through the public hostname, **never** localhost, `127.0.0.1` or the raw IP | Through the SSH tunnel at `localhost:9443` | `stack.py verify` targets `https://maps.labouffe.in`; the tunnel stays only for operator access |
| Time | Every image in UTC | Not checked | Assert `TZ=UTC` per image |

## Cloudflare details that change the design

- **Full (strict)** needs a certificate trusted by Cloudflare, so an Origin CA certificate works and Let's Encrypt is
  not needed. Caddy's ACME issuance behind the orange cloud is dropped. `REVERSE-PROXY.md` is rewritten to match.
- **HTTP to origin.** In Full mode Cloudflare reaches the origin over the visitor's scheme, so a plain-HTTP visitor
  arrives on port 80. Either Caddy listens on 80 (Cloudflare ranges only) and redirects, or a redirect rule for this
  one hostname is added at Cloudflare. Zone-wide "Always Use HTTPS" would also change `labouffe.in`.
- **Client address.** Every request arrives from a Cloudflare address. The gateway keys its per-client limits, including
  30 sign-ins per hour, on the **last** `X-Forwarded-For` hop when the peer is a trusted proxy (read in ApiGateway
  `RateLimiterConfig.clientAddress`). Unless Caddy rewrites that hop, unrelated visitors would share Cloudflare's
  addresses and therefore budgets. The fix is for Caddy to trust only Cloudflare's ranges, take `CF-Connecting-IP`, and
  set `X-Forwarded-For` to `{client_ip}`. That Caddy behaviour comes from its documentation, so Phase 8 proves the
  forwarded value in a test.
- **Platform limits.** Cloudflare caps request bodies at 100 MB on the free plan and closes an origin response after
  100 s. The Maps upload and long-request bounds must be checked against both; not yet checked.
- **Caching.** The zone's cache level is "Aggressive". Private routes send `Cache-Control: private, no-store`
  (`internal/identity/java_relay.go`). Public map data is addressed by its release hash, so caching it is safe. Each
  route's cache behaviour still has to be proved through Cloudflare.
- **Zone settings** (minimum TLS 1.0, Always Use HTTPS off) apply to `labouffe.in` as well, so changing them is the
  user's call.

## Gates outside deployment mechanics

1. **Identity (decision D1).** `REVERSE-PROXY.md` specifies that the Maps edge calls the Food Delivery IdentityService on
   the other server over mTLS on 8446, so Maps users are labouffe.in users with real SMS OTP. The Java changes that
   needs, [IdentityService PR #4](https://github.com/parthu-reddy/IdentityService/pull/4) and
   [ApiGateway PR #3/#4](https://github.com/parthu-reddy/ApiGateway/pull/4), are merged (`gh pr view`, 3 Dec 2026), but not yet released to labouffe (H10a). Today's
   server runs its own stand-in IdentityService with synthetic OTP only.
2. **Map data (H6).** Real data needs the recorded source, data-rights and coverage gates (`G-DATA-RIGHTS`,
   `G-COVERAGE-SOURCE`, `G-POSTAL-SOURCE`). Without them, a public site serves only synthetic fixtures.
3. **Acceptance.** 28 of 507 original scenarios remain.
4. **Operations.** Database backups off the VM, monitoring and alerts (Food Delivery uses Prometheus rules), and disk:
   45 GB, below the 200 GB acceptance target.

## Separate finding in the Food Delivery Deployment repository

`Deployment/certs/private.pem` is **tracked in Git** (since `cb0f752`). It is the JWT signing private key that
`docker-compose.yml` mounts for IdentityService (`JWT_PRIVATE_KEY_PATH=file:/certs/private.pem`). The repository is
private, but this is the same class of exposure as the 2026-07 `.env` incident. Rotating it and removing it from
history is the user's decision. Maps must not reuse that key or the `*.labouffe.in` origin key.
