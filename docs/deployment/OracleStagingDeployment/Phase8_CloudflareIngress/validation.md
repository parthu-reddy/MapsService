# Phase 8 validation

```bash
python3 scripts/deploy/caddy_contract.py
python3 scripts/deploy/stack.py verify   # always https://<public_hostname> from the config
python3 scripts/deploy/cloudflare_ranges.py --check
```
The isolated Caddy fixture runs the production Caddyfile's own global options and gateway `reverse_proxy` block (read
from `deploy/Caddyfile.cloudflare`) on the pinned Maps proxy image. It proves `trusted_client_ip`,
`trusted_ignores_spoofed_xff`, `trusted_xff_alone_ignored`, `untrusted_header_rejected` and `untrusted_xff_rejected`,
exits non-zero on any failure, then removes its containers, network, and files.

Named assertions, from the Mac through Cloudflare:
- `tls_edge`: the certificate Cloudflare serves for the hostname verifies with the default trust store;
- `origin_strict`: from the VM, `openssl s_client -servername <hostname>` to the origin shows a Cloudflare Origin CA
  certificate whose parsed SAN set contains exactly `DNS:<hostname>`, with more than 30 days left, and whose SHA-256
  fingerprint equals the installed `private/origin.crt` (a renewal the proxy has not loaded fails);
- `sign_in`, `revoked_like_unknown`: a synthetic 9000xxxxxx number signs in through the hostname (OTP read from the
  VM's identity cache), signs out, and the revoked cookies then look exactly like random never-issued ones;
- `http_redirect`: `http://maps.labouffe.in/` redirects to `https://maps.labouffe.in/`;
- `origin_closed`: a direct TCP connect from the Mac to the VM's 443 and 80 fails (the Mac is not a Cloudflare
  address);
- `session`, `closed:*`, `web_index`, `web_assets`: as in Phase 5, through the hostname;
- `unknown_api_404`: `/api/does-not-exist` is 404 and not HTML;
- `private_not_cached`: two reads of `/api/v1/maps-session/session` show `cf-cache-status: BYPASS` or `DYNAMIC`;
- `ranges_current`: today's Cloudflare list has the pinned hash.

**Known gap since 22 December 2026:** with the H8d cache rule on, `map:tile`, `map:coverage` and `map:tile_conditional` can be
answered from Cloudflare's cache, because `stack.py` requests the same release URLs on every deploy and does not read
`cf-cache-status` for tiles. A pass proves the bytes users get, not that the VM can still serve tiles. `map:profile_health`
only proves that the containers run without restarts.

Guard proof: every unit guard added in review was shown failing against its defect, then restored
(`tests/deploy/test_public_ingress.py`, `tests/deploy/test_stack_rollout.py`; list in the checklist). An edited range or
hash makes `host_setup.py`, `stack.py configure` and `cloudflare_ranges.pinned` refuse.
