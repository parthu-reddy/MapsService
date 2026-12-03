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

## PR #29 review fixes (3 December 2026)

- [x] Rollout: the recreate generation covers content and inode of every bind-mount source (`private/`, `compose.env`,
      `Caddyfile`, `web/`, repo `deploy/` and `Deployment/`); the final `up` starts only services not already started;
      `maps_bootstrap`'s password is reconciled from Vault before use; every Vault password is refused unless 64-hex
      before SQL interpolation. Live: `up` receipt `evidence/deploy/oracle-staging/stack/20261203T015425Z-up.json`
      (`recreated: true`, 11/11), then a second `up` reported `recreated: false`.
- [x] VM CA: `certificate_ca_days` 3650 (new CA notAfter 30 Nov 2036, leaves 3 Dec 2027, `openssl verify` OK); rotation
      when the CA cannot cover a new leaf plus the renewal window; leaves and stores reissued on CA change or store
      password change; `keytool -storepass:env`. Secret check `24cf8a8cf310633a` returned `secrets_ok`.
- [x] Vault: `--all` on every lookup, OCID and empty/`None` guards, 64-hex password validation, relay key normalised
      from either Base64 alphabet (padded or not) to 32 bytes of unpadded Base64URL; new relay keys stored as Base64URL.
- [x] Public verify is the only verify (tunnel mode, `--origin` and Caddy-local-CA code removed): case-insensitive
      headers, `unknown_api_404`, synthetic `sign_in` and `revoked_like_unknown` through the hostname, exact SAN set,
      30-day lifetime and served-equals-installed fingerprint in `origin_strict`; every failure is a named `False`.
      Receipt `evidence/deploy/oracle-staging/stack/20261203T015533Z-verify.json`: 17/17.
- [x] Pinned Cloudflare ranges are validated against their SHA-256 by `host_setup.py`, `stack.py configure` and
      `cloudflare_ranges.pinned`; `--check` still matches today's list (`ec7cbcfa…`). Host check: all assertions ok.
- [x] Caddy contract runs the production global options and gateway `reverse_proxy` block from
      `deploy/Caddyfile.cloudflare`, adds spoofed `X-Forwarded-For` cases and exits non-zero on failure. Run
      `5ddd00293ed091ef`: 5/5 ok; fixture containers and network removed (0 left).
- [x] Plan item 5 limits, read from code (not load-tested): the largest Maps domain body is 10,000,000 bytes (edge
      `uploadBackstop` in `internal/identity/java_upload.go`), a tenth of Cloudflare's 100 MB cap. After the body, the
      edge `javaOperationLimit` (3 s) and ApiGateway `main` `7a127e6` `response-timeout: 3s` bound the origin response,
      and even an unbuffered 10 MB upload at the edge's 128 KiB/s floor plus those limits is about 81 s, under
      Cloudflare's 100 s.
- [x] Image inspection after rollout: `evidence/deploy/oracle-staging/images/20261203T015622Z-images.json` 10/10.
- [x] Every new unit guard was shown failing against its defect and restored (21 mutations, including the PR's original
      relay normalisation); 77 deployment tests, `validate_plan.py`, `repository_guard.py` and `make contracts-check`
      pass. One mutation (dropping the URL→standard alphabet translation) is not caught on macOS, whose `base64 -d`
      accepts both alphabets; the PR's original logic is caught.
