# Phase 8 validation

```bash
python3 scripts/deploy/caddy_contract.py
python3 scripts/deploy/stack.py verify --origin https://maps.labouffe.in
python3 scripts/deploy/cloudflare_ranges.py --check
```
The isolated Caddy fixture proves `trusted_client_ip` and `untrusted_header_rejected` using the pinned Maps proxy
image, then removes its containers, network, and files.

Named assertions, from the Mac through Cloudflare:
- `tls_edge`: the certificate Cloudflare serves for the hostname verifies with the default trust store;
- `origin_strict`: from the VM, `openssl s_client -servername maps.labouffe.in` to the origin shows the Cloudflare
  Origin CA certificate with that SAN;
- `http_redirect`: `http://maps.labouffe.in/` redirects to `https://maps.labouffe.in/`;
- `origin_closed`: a direct TCP connect from the Mac to the VM's 443 and 80 fails (the Mac is not a Cloudflare
  address);
- `session`, `closed:*`, `unknown_api_not_html`, `web_index`, `web_assets`: as in Phase 5, through the hostname;
- `private_not_cached`: two reads of `/api/v1/maps-session/session` show `cf-cache-status: BYPASS` or `DYNAMIC`;
- `ranges_current`: today's Cloudflare list has the pinned hash.

Guard proof: drop one range from a scratch Caddyfile render, so the unit test must fail. Point verify at the raw IP;
it must refuse, because verification never targets it.
