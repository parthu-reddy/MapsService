# Phase 5 validation

```bash
python3 scripts/deploy/stack.py status --check
```
Exit 0 only if `docker compose ps --format json` shows every non-profile service `running`, and every service with a
health check `healthy`; `secrets-init` exited 0; every restart count is 0; no service outside the two compose files.

```bash
python3 scripts/deploy/stack.py verify            # tunnel origin
python3 scripts/deploy/stack.py verify   # through the public hostname (tunnel mode retired in Phase 8)
```
Assertions, each named on failure:
- `session`: `GET /api/v1/maps-session/session` returns 200 with JSON through proxy, gateway and edge;
- `sign_in`: a synthetic test phone completes OTP sign-in through `local_identity_client.py`, and an authenticated read
  succeeds; an unknown session is refused the same way as a revoked one;
- `closed_paths`: `/healthz`, `/readyz`, `/metrics`, `/actuator`, `/actuator/health` and `/maps-service/x` return 404,
  never the HTML app;
- `unknown_api`: `/api/does-not-exist` is not the HTML app;
- `web`: `/` returns the HTML app, and each `/assets/<name>` it references returns the right MIME type;
- `exposure`: from the Mac, a TCP connect to the server's 80, 443, 5432, 6379, 8080, 8081, 8443, 8446, 8780 and 9443 fails,
  and `docker ps` shows no container port published beyond loopback;
- https mode only: the certificate verifies with Python's default trust store, the SAN equals the hostname, more than 14
  days remain, `http://` redirects to `https://`, and a TLS request whose Host differs from its SNI returns 421
  (`strict_sni_host`).

Guard proof: stop the gateway container; `verify` must exit 2 with `session`, `sign_in` and `revoked_like_unknown`
failed and a receipt written (an unreachable hop is status 0, never a crash or a pass); `up` restores it.

```bash
python3 scripts/deploy/stack.py up    # run twice: the second reports recreated=false and restarts nothing
```
`up` hashes the placed `private/` tree and `compose.env`; a difference from `/opt/maps/runtime/applied-generation`
force-recreates every service, because Compose does not restart a container when only a mounted file changed.
Unit proof: `UpScript.test_changed_mounted_configuration_recreates_services`, seen failing with the rule disabled.
