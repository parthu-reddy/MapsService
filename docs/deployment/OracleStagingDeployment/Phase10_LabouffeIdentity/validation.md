# Phase 10 validation

```bash
python3 -m unittest discover -s tests/deploy
python3 scripts/testing/mutate.py tests/deploy/mutations/phase10.json --out evidence/deploy/oracle-staging/mutations/phase10
python3 scripts/deploy/stack.py verify                  # after the deploy; add --phone N only for sign_in_shape
```
- `identity_reachable`: from inside the edge container's network namespace, a TLS handshake to the labouffe identity
  endpoint completes with the edge's client certificate, the server certificate verifies against the configured CA and
  its IP, and the listener answers HTTP;
- `identity_refuses_strangers`: the same listener is reached without a client certificate and answers nothing;
- `sign_in_shape`: `POST /api/v1/maps-session/otp` with a valid session and CSRF returns `sent: true` for a number the
  user names for this check (`--phone`); without it the check is reported `PENDING`, never passed;
- `no_standin`: no `identity`, `identity-cache` or `identity-database` container, no stand-in volume and none of the
  stand-in's private files or `repo/Deployment` remain on the Maps VM (`reconcile --apply` removes them).

Unit guards: `tests/deploy/test_stack_configure.py` (`LabouffeIdentity`), `tests/deploy/test_public_ingress.py`
(`LabouffeIdentityChecks`, run against fake docker/nsenter/openssl binaries; sign_in_shape), `tests/deploy/test_operate.py`
(`IdentityChecksEverywhere`, reconcile), `tests/deploy/test_stack_rollout.py` (no stand-in). Each is proven red by
`tests/deploy/mutations/phase10.json`.

Guard proof on the server: render the probe with a wrong port and run it, so `identity_reachable` must fail with
`connected=no` (the unit test `test_a_wrong_identity_port_fails_reachable_with_a_named_cause` does the same in a scratch
render):

```bash
python3 -c "import sys,json; sys.path.insert(0,'scripts/deploy'); import stack, remote; c=stack.load_config(); \
c['identity']=dict(c['identity'], url=c['identity']['url'].replace(':8446', ':8447')); \
print(stack.identity_verify(c, remote.load_target()))"
```
