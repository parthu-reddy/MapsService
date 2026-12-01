# Phase 4 validation

```bash
make deploy-test
python3 scripts/deploy/stack.py configure --check
python3 scripts/deploy/stack.py configure --expect-noop
```
`configure --check` exits 0 only if every named assertion holds:

| Name | Assertion |
|---|---|
| `server_matches` | the server's listing of every managed tree and file (path, numeric owner, mode, SHA-256; compared, never printed) equals the expected one, with no extra files |
| `compose_variables` | every `${NAME:?…}` in both compose files (JSON walk) is non-empty in `compose.env`, and `compose.env` has no name compose doesn't read |
| `private_dir_mode` | `/opt/maps/runtime/private` is 0700, owned by root |
| `ca_key_not_sent` | no `ca-key.pem`, CSR, extension file or `state.json` on the server |
| `local_ignored` | `git check-ignore` holds for every local private file |
| `caddyfile_identical` | the served Caddyfile is byte-identical to `deploy/Caddyfile.production.example` |
| `certificate:<name>` | each leaf verifies against the CA and has more than `certificate_renew_days` left |

`--expect-noop` exits 1 if a `configure` would change anything.

Guard proof (done): tamper with one server byte and add a stray file; `--check` names both; `configure` repairs them.
Container permission proof (done): uid 999 can read `database_password` through compose's bind mount; uid 1000 cannot.
