# Phase 10 checklist

Pitfalls applied: CP-037 (inputs from the recorded public material, not asked again), CP-066 (mutation kills on the
intended test), CP-098; new: CP-100, CP-101.

- [x] Read the merged IdentityService and ApiGateway code for the 8446 listener, the trusted client identity and the
      Maps profile; record the exact settings the edge needs (from source, not from the PR text). (3 Dec 2026, H10a.)
- [x] H10a: Java PRs merged and released to labouffe (Deployment PRs #1, #2); 8446 ingress opened for the Maps server
      only (H10b, user 7 Dec 2026). From the Maps VM: TCP connect open, 4-5 ms. Read-only preflight from the VM host with
      the edge's client certificate and the repository CA: TLS 1.3 verified, listener answered HTTP 404
      `{"version":1,"active":false,"code":"NOT_FOUND"}`; without a certificate: `tlsv13 alert certificate required`.
      The preflight showed the probe's `^HTTP` anchor missing OpenSSL's real output (CP-101 recurrence): fixed,
      test-first (fake now prints the real shape, seen red), mutation `answer_anchored_to_line_start` killed
      (`evidence/deploy/oracle-staging/mutations/phase10-anchor/`).
- [x] Certificates exchanged: labouffe's server CA in `deploy/identity/labouffe-maps-identity-ca.pem` (SHA-256 recorded
      in the `identity` block, refused if different; tracked despite the `*.pem` ignore); labouffe trusts
      `maps-internal-ca` and `spiffe://maps.local/edge`, which `internal_ca.sh` issues as edge-client.
- [x] Code (7 Dec 2026, uncommitted): edge adapter rendered from the `identity` block; stand-in removed from the server
      compose list, `up`, Vault, internal CA, host setup and `stack.py otp`; `expected_services` is 13 with its test;
      `identity_reachable`, `identity_refuses_strangers`, `no_standin` in verify/deploy/reboot-check; `sign_in_shape` with
      `verify --phone`, otherwise PENDING; `reconcile --apply` removes stand-in containers, volumes and private files.
- [x] Unit guards: `python3 -m unittest discover -s tests/deploy` 204 passed (2 Linux-only skips);
      `tests/foundation/test_production_deploy.py` (local stand-in overlay) 20 passed. Mutations
      `tests/deploy/mutations/phase10.json`: 25/25 killed on their intended tests (receipts
      `evidence/deploy/oracle-staging/mutations/phase10/` for 21, and `phase10-rerun/` for the 4 rewritten after the
      first run showed 2 survivors and 1 weak mutation). The gitignore guard was seen red with the exception removed.
- [ ] Deploy after H10b: user asks to commit; `python3 scripts/deploy/ship.py --skip-publish` (no image changes);
      `python3 scripts/deploy/stack.py reconcile --apply`; `stack.py verify` with the three identity checks green; the
      wrong-port guard proof from `validation.md` fails `identity_reachable` with `connected=no`.
- [ ] `sign_in_shape` with a number the user names (H10c, optional).
- [ ] User signs in with their own labouffe account through `https://maps.labouffe.in` (user observation).
