# P05-T028 compressed-body variant

`P05-T028` stays unfinished. Its uncompressed half meets the original procedure. Its compressed half cannot run as written through the deployed chain.

## What the original procedure requires

- `preconditions:1` asks for compressed and uncompressed bodies at L−1, L and L+1.
- `expected:0` says excess bytes return 413 `PAYLOAD_TOO_LARGE` before costly parsing, and that no truncation occurs.

## What the code does

- `MapsGatewayFilter` (ApiGateway, line 119 at `c2cbdb1`) refuses any request that carries `Content-Encoding` with 415 `REQUEST_ENCODING_REFUSED`. It does this before reading a body byte or forwarding anything.
- This has been the Maps ingress policy since ApiGateway `9740752` (4 November).
- The Go edge has a gzip path with an expanded-size limit (`internal/platform/httpapi/controls.go`). The deployed chain never reaches it.
- No Maps contract, integration document or ApiGateway document says whether compressed request bodies are supported.

## What was observed

Observed on the owned stack in `P05-T028-runtime.json`, 126 cases:

- **Uncompressed:**
  - L+1 gets 413 `PAYLOAD_TOO_LARGE` from the edge, with no body read and no identity events.
  - At L and L−1, a signed-in actor's body is read in full. Only owner A's four changes apply, including an exact-limit body padded with trailing spaces, so nothing was truncated.
  - Anonymous and revoked callers get 401 `SIGN_IN_REQUIRED` without a body read.
  - The machine client's bearer token on a cookie route is refused by the gateway with 400 `MIXED_CREDENTIAL_REFUSED`.
- **Compressed:** every case gets 415 `REQUEST_ENCODING_REFUSED` from the gateway, or 400 first for the machine client. None reaches the edge.

## Decision needed

Only the user can decide which of these is the contract:

1. **Keep the refusal.** Compressed request bodies stay unsupported at public ingress. The compressed variant is then inapplicable and needs an explicit, recorded decision. It cannot be silently passed, because the original text expects 413.
2. **Accept compressed bodies.** ApiGateway forwards gzip bodies, and the edge's expanded-size limit enforces L. The compressed L−1/L/L+1 cases are then re-run.

All evidence keeps `production_ready=false`.
