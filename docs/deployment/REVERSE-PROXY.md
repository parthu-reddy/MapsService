# Deployment DNS, TLS and reverse-proxy contract

This is a configuration/runbook contract. A real deployment, DNS control,
public TLS issuance/renewal and native amd64 capacity have not been executed.
No cloud account or paid provision is requested during local foundation work.

## Public origin and path

The operator supplies a canonical HTTPS origin and base path before production
publication, for example the reserved documentation values
`https://maps.example.com` and `/maps/`. This is configuration, not a URL
constructed from arbitrary `Host`, `Forwarded` or `X-Forwarded-*` headers.
The Go scaffold generates no absolute external URLs from those headers.
The TLS gateway enables `strict_sni_host on`: a TLS request whose Host differs
from its negotiated SNI is rejected with 421. This is explicitly configured;
an unconfigured Caddy host route can otherwise produce an empty 200 response.
See the [Caddy server option](https://caddyserver.com/docs/caddyfile/options#strict_sni_host).

Build the browser with `MAPS_PUBLIC_BASE=/maps/`. Its relative API base and home
link use the same build-time base. `prepare_stack.py --base /maps/` validates
slash-delimited path segments and renders the matching gateway configuration.
The gateway redirects `/maps` to `/maps/` with a relative Location and strips
exactly that prefix before routing. APIs are handled before the SPA fallback;
unknown API routes must not return the HTML application. Unknown outer paths
return 404. Existing private data ports have no host publication.

## Production configuration requirements

1. Select a hostname controlled by the deployment operator. Configure A and/or
   AAAA records to the intended ingress host. Do not publish an AAAA record to
   an unreachable IPv6 host. Record DNS ownership and actual resolution evidence.
2. Admit the source/release and approve deployment independently. Use immutable
   image digests and a native-target build/runtime check before rollout.
3. Adapt `deploy/Caddyfile.production.example` with `MAPS_PUBLIC_HOST` set to
   that hostname. The supplied example uses `/maps/`; change the browser build
   and all proxy paths together if choosing a different base. Validate config
   in an isolated environment before applying it.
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
