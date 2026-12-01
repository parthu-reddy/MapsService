# Phase 5 checklist

- [x] Implement `stack.py up | down | status | tunnel | otp | verify` (1 Dec; `tests/deploy/test_stack_rollout.py`).
- [x] Make `local_identity_client.py` take its OTP source as a parameter (local docker exec or the remote helper); update
      its existing callers in the same change.
- [x] First `up` in tunnel mode (receipts `evidence/deploy/oracle-staging/stack/`); keep first-failure logs (`docker compose logs`, bounded, secrets never present).
- [x] `verify` green through the tunnel: 13/13, `stack/20261201T091331Z-verify.json`.
- [x] Second `up` is a no-op: no container restarted, `recreated: false` (`stack/20261201T091401Z-up.json`).
- [x] Guard proof: gateway stopped → `session`, `sign_in`, `revoked_like_unknown` fail, exit 2
      (`stack/20261201T091738Z-verify.json`); after `up`, 13/13 again.
- [ ] User signs in from their own browser through the tunnel (user observation; not claimed by the agent).
- [x] H5 provided 1 Dec: `maps.labouffe.in` behind Cloudflare. HTTPS moved to Phase 8 (origin certificate, not ACME).
