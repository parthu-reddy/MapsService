# Phase 8 checklist

- [x] H8a origin certificate placed on the VM (agent verifies: issuer Cloudflare Origin CA, SAN `maps.labouffe.in`,
      key matches the certificate, more than 30 days left). Install run `ba4473677362243a`; hashes match H8a and the
      Mac private-key copy was deleted.
- [x] `cloudflare_ranges.py` pins the 15 IPv4 ranges with SHA-256 `ec7cbcfadc91344da6b906b2c564ddd0c9f35de1054f50502762743fee07c5bf`;
      `host_setup.py` uses those ranges for `DOCKER-USER`. Converge run `66de76d10136d092` and the subsequent check
      passed all 17 host assertions (`evidence/deploy/oracle-staging/host/20261202T055151Z-check.json`).
- [x] H8b OCI ingress rules supplied for all 15 ranges; public `origin_closed` verification from the Mac confirms
      direct 80/443 and other stack-port connections fail.
- [x] Caddyfile: origin certificate, port-80 redirect, trusted proxies and client IP; `REVERSE-PROXY.md` rewritten.
- [x] Unit coverage asserts exactly the pinned ranges and trusted `CF-Connecting-IP` / `X-Forwarded-For` configuration.
      Isolated Caddy contract run `5d5a1eb6ca88b378` proved trusted client-IP forwarding and rejection of an untrusted
      peer's supplied header, with fixture cleanup.
- [x] `stack.py verify --origin https://maps.labouffe.in` green: all 15 assertions in
      `evidence/deploy/oracle-staging/stack/20261202T061653Z-verify.json`. Image inspection run
      `2a734a26c34c6fdb` also passed 10/10 pinned-digest and linux/arm64 checks.
