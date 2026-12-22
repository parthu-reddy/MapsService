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

## PR #29 review (3 December 2026)

- Bind mounts pin inodes and Compose ignores mounted-file changes; the generation hashed only `private/` and
  `compose.env`, so a renewed origin certificate or a new web build could stay unserved. It now covers every mount
  source's content and inode, and `origin_strict` compares the served certificate with the installed file.
- The VM CA expired with its leaves. It now lives ten years and rotates (with every leaf) before it could undercut one.
- My first fix guessed the Vault OCID prefix from the test fake (`ocid1.secret`); real IDs are `ocid1.vaultsecret`. It
  failed closed on the VM with no file changed. The fake now prints real-shaped IDs and the guard was proven red.
- The CA-key uniqueness scan used `find -size 2k`; the new 2484-byte key never matched. It is now `-size -16k`, and the
  check prints named failures instead of an opaque `remote_failed`.
- Shared lesson recorded as CP-088.

## Cache rule for public tiles (22 December 2026)

- The cache rule was proposed and enabled before anyone checked what reads tiles through Cloudflare. `stack.py verify` did,
  at URLs that stay the same between releases, so a cached `HIT` could have passed a deploy whose tile server was down.
  Before caching a route, list every check that uses it as proof of the origin. `map:origin_tiles` now reads the VM itself.
- The first version of its test did not notice a probe that ignored the HTTP status: every broken server in it also sent
  wrong bytes. A planted defect survived and showed it; one case now sends the right bytes with an error status.
