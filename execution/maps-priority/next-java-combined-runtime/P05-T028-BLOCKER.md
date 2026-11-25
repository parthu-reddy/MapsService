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

## Decision — 25 November 2026

The user decided to **keep the refusal**. Compressed request bodies are not supported at Maps public ingress. ApiGateway's 415 `REQUEST_ENCODING_REFUSED` is the contract. ApiGateway `33ef230` pins it with a test that failed when the refusal was removed.

- **Status:** the original scenario stays unfinished, with ledger status `deferred_by_existing_scope` and `parked_by_user`. Its compressed variant (`preconditions:1`) and its 413 expectation (`expected:0`) have no supported product path. A pass on a narrowed reading would change the procedure. This follows the precedent for user-parked variants (P11-T008, P11-T009, XC-T026).
- **Reopening:** only if the user decides that ingress should accept compressed bodies.

All evidence keeps `production_ready=false`.
