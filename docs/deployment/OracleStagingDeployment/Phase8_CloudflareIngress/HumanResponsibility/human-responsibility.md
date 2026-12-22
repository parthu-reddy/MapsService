# Phase 8 — human responsibility

## H8a — Origin certificate for maps.labouffe.in (Cloudflare dashboard)

1. Cloudflare → `labouffe.in` → SSL/TLS → Origin Server → **Create Certificate**.
2. Key type RSA (2048) or ECDSA, hostnames **only** `maps.labouffe.in`, validity your choice (15 years is the default).
3. Save the certificate as `maps-origin.crt` and the private key as `maps-origin.key` in
   `Phase8_CloudflareIngress/HumanResponsibility/resources/`. That folder is gitignored, so the files never enter Git.
   Cloudflare shows the key only once.
4. Tell the agent. It inspects the files, places them on the VM with the exact modes, records their SHA-256 (not their
   content) in the checklist, and then deletes the key from the Mac.

## H8b — OCI ingress, Maps account (console)

In the Maps instance's VCN security list (or NSG), add ingress TCP **443** and TCP **80**, source each Cloudflare IPv4
range from <https://www.cloudflare.com/ips-v4>. The agent gives you the exact current list.
Remove any `0.0.0.0/0` rule for 80/443 if one exists. Port 22 stays as it is.

## H8c — Optional, Cloudflare

To keep plain HTTP from reaching the origin at all, add a redirect rule for `maps.labouffe.in` only. Without it, Caddy
redirects. Zone-wide settings (minimum TLS 1.0, Always Use HTTPS off) also affect labouffe.in and are yours to change.

- **Blocks:** public access only. Phases 9 and 11 can proceed through the tunnel meanwhile.

## H8d — Cache rule for public map tiles

Cloudflare picks what to cache by file extension and `.mvt` is not on its default list, so without this rule every tile
request reaches the VM. The rule lives only in the Cloudflare account. To recreate it: Cloudflare → `labouffe.in` →
Caching → Cache Rules → **Create rule** (it uses one of the free plan's 10).

| Setting | Value |
|---|---|
| Rule name | `Public map tiles` |
| Match (Custom filter expression → Edit expression) | the expression below |
| Cache eligibility | Eligible for cache |
| Edge TTL | Use cache-control header if present, bypass cache if not |
| Browser TTL | Respect origin TTL |
| Everything else (cache key, Vary, status code TTL) | not set |

```text
(http.host eq "maps.labouffe.in" and starts_with(http.request.uri.path, "/public/") and ends_with(http.request.uri.path, ".mvt") and http.request.uri.query eq "")
```

- **Keep the hostname condition.** The zone also serves the food delivery app. Never use the "Cache everything" template.
- **The server decides.** Release tiles send `public, max-age=31536000, immutable`; live tiles and errors send `no-store`
  (`internal/publicmaps/hosting.go`). Requests with a query string do not match.
- **Check it:** request one tile twice. `cf-cache-status` is `MISS`, then `HIT`, and the `HIT` still carries
  `access-control-allow-origin: *`. `/` and `/api/` stay `DYNAMIC` or `BYPASS`.
- **A new map release needs no purge:** the tile URL contains the release's manifest hash.
- **Withdrawing a release needs a purge** (Caching → Configuration), or Cloudflare may keep serving its tiles. A purge
  does not reach copies already in browsers.
- **To undo it:** disable the rule, then purge.
