# Phase 8 — Public ingress at maps.labouffe.in through Cloudflare

**Goal:** `https://maps.labouffe.in` serves the app through Cloudflare (proxied, Full (strict)). The origin accepts
connections **only** from Cloudflare, and every check runs through the public hostname (Food Delivery standard:
"verification targets the hostname, never localhost or the raw IP").

## Design

1. **Origin certificate (decision 3):** a Cloudflare Origin CA certificate for `maps.labouffe.in` (H8a). It is placed
   on the VM at `/opt/maps/runtime/private/origin.{crt,key}` (key 0400), never in Git or evidence. Caddy uses
   `tls /run/maps/origin.crt /run/maps/origin.key`; ACME is off. The deployment uses `deploy/Caddyfile.cloudflare`;
   `deploy/Caddyfile.production.example` stays the local fixture proxy. `docs/deployment/REVERSE-PROXY.md` is rewritten
   for this, and Caddy's internal CA and ACME notes are deleted.
2. **Only Cloudflare reaches the origin.** The ranges come from `https://www.cloudflare.com/ips-v4`. They are fetched by
   `scripts/deploy/cloudflare_ranges.py`, hashed and pinned in `config/deploy/oracle-staging.json`; `--check` reports
   drift. Two layers enforce them: the OCI security list or NSG (H8b) and the `DOCKER-USER` chain from Phase 2. Both
   allow TCP 443 and 80 from those ranges only.
3. **HTTP.** In Full mode a plain-HTTP visitor reaches the origin on 80. Caddy answers 80 with a permanent redirect to
   `https://maps.labouffe.in`. A Cloudflare rule for this one hostname is an alternative (H8c); zone-wide "Always Use
   HTTPS" would change labouffe.in too.
4. **Real client address.** The gateway keys limits on the **last** `X-Forwarded-For` hop when the peer is a trusted
   proxy (read in `ApiGateway` `RateLimiterConfig.clientAddress`). Caddy gets `trusted_proxies static <Cloudflare
   ranges>`, `client_ip_headers CF-Connecting-IP`, and `header_up X-Forwarded-For {client_ip}`. That last hop is then
   the visitor, never a Cloudflare address shared by everyone. Its effect is proved in a test, not assumed.
5. **Edge cases checked through Cloudflare:** the 100 MB request-body cap, the 100 s origin timeout against Maps upload
   and processing bounds, and the zone's "Aggressive" caching. Private routes must come back `cf-cache-status: BYPASS`
   or `DYNAMIC`; hash-addressed public data may be cached.
6. **Origin.** `MAPS_PUBLIC_ORIGIN` and the edge `public_origin` are `https://maps.labouffe.in`. The proxy binds
   0.0.0.0:80/443, which only Cloudflare can reach. The Phase 5 tunnel mode (`access_mode`, `tunnel_port`,
   `stack.py tunnel`) is removed: every check, sign-in included, runs through the public hostname.
