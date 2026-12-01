# Phase 8 checklist

- [ ] H8a origin certificate placed on the VM (agent verifies: issuer Cloudflare Origin CA, SAN `maps.labouffe.in`,
      key matches the certificate, more than 30 days left).
- [x] `cloudflare_ranges.py` pins the 15 IPv4 ranges with SHA-256 `ec7cbcfadc91344da6b906b2c564ddd0c9f35de1054f50502762743fee07c5bf`;
      `host_setup.py` uses those ranges for `DOCKER-USER` and its existing checks. Live host convergence waits for H8b.
- [ ] H8b OCI ingress rules; agent verifies from the Mac that 443 is closed to a non-Cloudflare source.
- [x] Caddyfile: origin certificate, port-80 redirect, trusted proxies and client IP; `REVERSE-PROXY.md` rewritten.
- [ ] Unit test that the rendered Caddyfile holds exactly the pinned ranges is present, along with static assertions for
      trusted `CF-Connecting-IP` / `X-Forwarded-For`. The local Caddy contract test proving forwarding from trusted
      peers and rejection of untrusted peers remains to be run before public cutover.
- [ ] `stack.py verify --origin https://maps.labouffe.in` green.
