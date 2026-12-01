# Phase 10 validation

```bash
python3 scripts/deploy/stack.py verify --origin https://maps.labouffe.in
```
- `identity_reachable`: from inside the edge container, a TLS handshake to the labouffe identity endpoint completes
  with the configured client certificate, and the server certificate verifies against the configured trust;
- `identity_refuses_strangers`: the same handshake without the client certificate is refused;
- `sign_in_shape`: `POST /api/v1/maps-session/otp` with a valid session and CSRF returns `sent: true` for a number the
  user names for this check;
- `no_standin`: no `identity`, `identity-cache` or `identity-database` container runs on the Maps VM.

Guard proof: point the edge at a wrong identity port in a scratch render, so `identity_reachable` must fail with a
named error, and restore it.
