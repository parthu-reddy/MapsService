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
- [x] Certificates exchanged: labouffe's server CA in `deploy/identity/labouffe-maps-identity-ca.crt` (SHA-256 recorded
      in the `identity` block, refused if different; a `.crt` because the repository guard refuses every `*.pem` path); labouffe trusts
      `maps-internal-ca` and `spiffe://maps.local/edge`, which `internal_ca.sh` issues as edge-client.
- [x] Code (7 Dec 2026, committed `55db62a5d`): edge adapter rendered from the `identity` block; stand-in removed from the server
      compose list, `up`, Vault, internal CA, host setup and `stack.py otp`; `expected_services` is 13 with its test;
      `identity_reachable`, `identity_refuses_strangers`, `no_standin` in verify/deploy/reboot-check; `sign_in_shape` with
      `verify --phone`, otherwise PENDING; `reconcile --apply` removes stand-in containers, volumes and private files.
- [x] Unit guards: `python3 -m unittest discover -s tests/deploy` 204 passed (2 Linux-only skips);
      `tests/foundation/test_production_deploy.py` (local stand-in overlay) 20 passed. Mutations
      `tests/deploy/mutations/phase10.json`: 25/25 killed on their intended tests (receipts
      `evidence/deploy/oracle-staging/mutations/phase10/` for 21, and `phase10-rerun/` for the 4 rewritten after the
      first run showed 2 survivors and 1 weak mutation). The gitignore guard was seen red with the exception removed.
- [x] Deployed 7 Dec 2026 (commit `55db62a5d`, user: "Yes, commit and deploy"). `ship.py --skip-publish` run 1 exited 1:
      deploy receipt `20261207T042622Z-deploy.json` (SHA-256 `e5820296…64bf`) had `identity_reachable` and
      `identity_refuses_strangers` green, new config live, no rollback, and failed only `no_standin`,
      `no_unexpected_services` and `image:identity*` on the still-running stand-in. This is expected: the first deploy
      cannot pass until `reconcile --apply` runs. Then `stack.py reconcile --apply` removed 3 containers, 2 volumes
      and 9 paths; a read-only `reconcile` re-run showed `standin_leftovers: []`, rc 0. `stack.py verify` rc 0
      (`20261207T042856Z-verify.json`, SHA-256 `da79ee5a…93dc`): the three identity checks green, `PENDING sign_in_shape`.
      Wrong-port proof (8447): `identity_reachable` and `identity_refuses_strangers` false, `connected=no` rc 124.
      `ship.py --skip-publish` run 2 exited 0: `20261207T043350Z-deploy.json` (SHA-256 `9d99d00d…aee2`) 69/69 checks,
      probe client answered, stranger refused, capabilities postal, routing and search true.
- [x] `app_sign_in` replaces `sign_in_shape` (2 January 2027): codes are typed at labouffe.in only, and Maps has no route for them any more.
- [x] Live sign-in through `https://maps.labouffe.in`, by the agent on the user's instruction (7 Dec 2026), with seeded
      Dev customer `******0417` (DummyData generator customers). Send code once (08:17:31Z): POST `/maps-session/otp`
      200. Dev lookup `GET labouffe.in/api/v1/auth/dev/otp?purpose=LOGIN` (08:17:46Z): HTTP 200, 6-digit `data`. Code
      entered, Continue (08:18:14Z): POST `/maps-session/login` 200. Then (08:18:31Z) `/maps-session/session` gave
      `authenticated: true`, the header showed "Signed in / Sign out" and the map was ready. One-time live check, not
      automated; the sign-in journey stays covered locally by `tests/e2e/identity/login.spec.ts`.
