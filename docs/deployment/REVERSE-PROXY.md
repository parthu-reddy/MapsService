# Deployment DNS, TLS and reverse-proxy contract

This is a configuration/runbook contract. A real deployment, DNS control,
public TLS issuance/renewal and native amd64 capacity have not been executed.
No cloud account or paid provision is requested during local foundation work.

## Public origin and path

Maps runs on its own server. The browser reaches only the front proxy, the proxy
reaches only the Maps gateway (ApiGateway, `maps` profile), and the gateway reaches
the Maps services. The edge calls Java IdentityService on the other server over
mTLS on port 8446; nothing else crosses servers. `deploy/compose.production.json`
is that stack. `deploy/compose.json` stays the local scaffold for `lifecycle.py`.
The step-by-step instructions for deploying it are in
[the integration handoff](https://github.com/parthu-reddy/RandomDocuments/blob/codex/maps-identity-authority-foundation/MapsIdentityGateway_2026-11-04/NewServerAndLocalStack_2026-11-05/INSTRUCTIONS.md).

The operator supplies a canonical HTTPS origin before production publication, for
example the reserved documentation value `https://maps.example.com`. The same
value is `MAPS_PUBLIC_ORIGIN` and the edge's `public_origin`. This is configuration, not a URL
constructed from arbitrary `Host`, `Forwarded` or `X-Forwarded-*` headers.
The Go scaffold generates no absolute external URLs from those headers.
The TLS gateway enables `strict_sni_host on`: a TLS request whose Host differs
from its negotiated SNI is rejected with 421. This is explicitly configured;
an unconfigured Caddy host route can otherwise produce an empty 200 response.
See the [Caddy server option](https://caddyserver.com/docs/caddyfile/options#strict_sni_host).

Build the browser with `MAPS_PUBLIC_BASE=/` and set the edge's `base_path` to `/`.
The gateway and edge accept only the bases `/` and `/maps-service/`, so the earlier
`/maps/` example cannot work with Java identity; a dedicated hostname needs no
prefix. The proxy sends `/api/*` and map data to the gateway before the web app
fallback, so unknown API routes never return the HTML application. Map data is
matched by its 64-hex release identity because the web build also emits
`/assets/<name>`. Process and operator paths return 404. Only the proxy publishes
ports; the local scaffold's `prepare_stack.py --base` remains for that scaffold.

## Production configuration requirements

1. Select a hostname controlled by the deployment operator. Configure A and/or
   AAAA records to the intended ingress host. Do not publish an AAAA record to
   an unreachable IPv6 host. Record DNS ownership and actual resolution evidence.
2. Admit the source/release and approve deployment independently. Use immutable
   image digests and a native-target build/runtime check before rollout.
3. Use `deploy/Caddyfile.production.example` with `MAPS_PUBLIC_HOST` set to that
   hostname. `scripts/dev/local_identity_stack.py` runs this exact file and
   `deploy/compose.production.json` locally, so use it to validate changes.
4. Expose only ingress TCP 80/443 as needed by the selected HTTPS challenge and
   redirects. Database/cache stay on the internal data network. If another
   upstream proxy is used, explicitly configure its trusted source ranges and
   the canonical public origin; never trust all forwarded headers globally.
5. Enable Caddy automatic HTTPS by using the hostname site address. The local
   development generator intentionally uses HTTP and `auto_https off`; it is
   not the production TLS configuration.
6. Give Caddy persistent writable `/data` storage for managed certificates and
   account state, restrict access and back up that state securely. Do not use
   the development tmpfs for production certificate storage or copy private
   keys into images, evidence, documentation or Git. `/srv` and app assets stay
   read-only. Keep public and internal networks distinct.
7. Verify the actual certificate chain, SAN, expiry, HTTPS redirect, base path,
   API responses, assets and external client access. Confirm no internal URLs
   or credentials appear in responses. Record a denied/unconfigured origin
   test according to the selected hosting/CORS policy.

## Certificate renewal and recovery

Caddy manages certificate renewal for the hostname configuration. Preserve its
state and keep the DNS/challenge path reachable. Monitor expiry independently,
alert well before expiration (at least 14 days), and retain renewal/error logs
with secrets redacted. Rehearse with an ACME staging issuer and a permitted test
hostname before using a production certificate; don't force repeated production
issuance just to test renewal. Actual successful renewal is an operator/runtime
acceptance gate, not established by parsing the Caddyfile.

If renewal fails, diagnose DNS/AAAA/firewall/challenge routing, issuer limits,
clock and persistent-storage permissions. Repair that cause and verify HTTPS
again. Keep the last still-valid certificate/release where permitted; do not
silently switch public production traffic to HTTP or disable verification.
Restoring a backup of certificate state needs restricted operator access.

## Local evidence boundary

The actual isolated six-service fixture proved loopback ingress, private-network
isolation, pinned-image starts, `/maps/` HTML/JS/API transport, ignored untrusted
forwarded host data and explicit unavailable-release/readiness responses. It did
not render the UI, acquire public certificates or approve production deployment.
The Go runtime now polls bounded dependency checks, while its required usable
domain-release and identity checks remain unimplemented/fail closed. `/readyz`
therefore stays 503 in the actual scaffold. Authenticated database/cache outage
recovery is tested separately with an infrastructure readiness adapter; it does
not establish ready data/identity recovery. See the [readiness contract](../development/READINESS.md).

The cache uses its image's non-root `valkey` account, read-only root and no added
capabilities. Caddy retains only the NET_BIND_SERVICE capability required by the
upstream executable's file capability; dropping it caused an actual exec failure
in the first run. These choices are recorded from observed behaviour rather than
claiming a blanket capability-drop configuration works for every image.
