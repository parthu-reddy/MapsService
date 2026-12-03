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
3. Use `deploy/Caddyfile.cloudflare` with `MAPS_PUBLIC_HOST` set to the public
   hostname and `MAPS_CLOUDFLARE_RANGES` set to the pinned ranges. The separate
   `deploy/Caddyfile.production.example` remains the local fixture proxy used by
   `scripts/dev/local_identity_stack.py`.
4. Expose only ingress TCP 80/443 as needed by the selected HTTPS challenge and
   redirects. Database/cache stay on the internal data network. If another
   upstream proxy is used, explicitly configure its trusted source ranges and
   the canonical public origin; never trust all forwarded headers globally.
5. For `maps.labouffe.in`, use a Cloudflare Origin CA certificate at
   `/opt/maps/runtime/private/origin.{crt,key}` and the explicit `tls` directive.
   Automatic HTTPS and ACME are off; port 80 permanently redirects to the canonical
   HTTPS hostname. Cloudflare remains configured for Full (strict).
6. Keep the Origin private key root-only (0400) on the VM and never copy it into
   images, evidence, documentation or Git. Cloudflare's pinned IPv4 ranges are the
   only trusted proxies and the only public sources allowed by OCI and
   `DOCKER-USER`. `/srv` and app assets stay read-only.
7. Verify the actual certificate chain, SAN, expiry, HTTPS redirect, base path,
   API responses, assets and external client access. Confirm no internal URLs
   or credentials appear in responses. Record a denied/unconfigured origin
   test according to the selected hosting/CORS policy.

## Certificate renewal and recovery

The operator renews the Cloudflare Origin certificate before expiry and installs
it with `scripts/deploy/origin_certificate.py`, which verifies the Origin CA
issuer, the exact SAN entry for the configured hostname, key match and more than
30 days' lifetime before deleting the local copy of the key. The proxy
bind-mounts the files by inode, so the running proxy keeps the old certificate
until `python3 scripts/deploy/stack.py up` recreates it (the new files change
its generation). Then run `python3 scripts/deploy/stack.py verify`: its
`origin_strict` check fails until the served certificate's fingerprint equals
the installed file.
Monitor expiry independently and alert at least 30 days before expiration. Keep
the last still-valid certificate during renewal; never silently switch public
production traffic to HTTP or disable verification.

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
