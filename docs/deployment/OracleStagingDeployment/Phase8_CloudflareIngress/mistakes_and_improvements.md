# Phase 8 mistakes and improvements

Recorded after Origin installation, host and OCI ingress checks, the Caddy component fixture, and public verification.

- The real issuer uses `CloudFlare` capitalization. Both installation and Origin verification now compare the issuer
  case-insensitively while retaining exact SAN and key-match checks.
- Tunnel-era rollout code fetched Caddy's retired local CA and rejected every public binding. HTTPS mode now skips that
  CA fetch, requires exactly the public 80/443 bindings, rejects other public bindings, and separately proves the Mac
  cannot connect directly to the origin.
- The private-response validation note was weaker than the implementation. Both now require two `BYPASS` or `DYNAMIC`
  Cloudflare cache statuses rather than merely accepting anything other than `HIT`.
- The first isolated Caddy fixture lacked short DNS aliases and over-escaped its response placeholder. Unique container
  names now receive explicit `backend`, `trusted`, and `untrusted` aliases; cleanup retains bounded logs on failure.
  Successful run `5d5a1eb6ca88b378` proved trusted client-IP forwarding and rejection of an untrusted spoofed header.

Verification: Origin install `ba4473677362243a`, host converge `66de76d10136d092` with all 17 checks, image inspection
`2a734a26c34c6fdb` with 10/10 checks, and public verification receipt
`evidence/deploy/oracle-staging/stack/20261202T061653Z-verify.json` with all 15 checks. Cloudflare ranges remain pinned
at SHA-256 `ec7cbcfadc91344da6b906b2c564ddd0c9f35de1054f50502762743fee07c5bf`.
