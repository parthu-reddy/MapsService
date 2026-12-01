# Phase 8 checklist

- [ ] H8a origin certificate placed on the VM (agent verifies: issuer Cloudflare Origin CA, SAN `maps.labouffe.in`,
      key matches the certificate, more than 30 days left).
- [ ] `cloudflare_ranges.py` with pinned hash; `DOCKER-USER` rules from it; `host_setup.py --check` asserts them.
- [ ] H8b OCI ingress rules; agent verifies from the Mac that 443 is closed to a non-Cloudflare source.
- [ ] Caddyfile: origin certificate, port-80 redirect, trusted proxies and client IP; `REVERSE-PROXY.md` rewritten.
- [ ] Unit test that the rendered Caddyfile holds exactly the pinned ranges, and a contract test against a local Caddy
      proving the gateway receives `X-Forwarded-For` equal to the `CF-Connecting-IP` from a trusted peer, and not from
      an untrusted one.
- [ ] `stack.py verify --origin https://maps.labouffe.in` green.
