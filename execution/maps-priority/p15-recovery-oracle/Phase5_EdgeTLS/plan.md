# Phase 5 — P15-T020: DNS, TLS, proxy base path and certificate renewal

Original: "Exercise redirects, conditional/range assets, API callbacks and renewal/expiry alert drill behind real
proxy." Pass:
- generated URLs use the correct public protocol, host and path, with no mixed content or open redirect;
- renewal and recovery, and the alert, are demonstrated;
- invalid TLS does not fall back to insecure protected traffic.

Decision of 3 Dec 2026 (`INPUT-DECISIONS.md` item 3): renewal is drilled on the internal-CA certificates, an expiry
alert covers the Cloudflare Origin CA certificate, and reissuing the origin certificate is a user step, recorded and not
drilled.

## Exact live steps

1. **Public probes** (no VM contact; anonymous traffic through Cloudflare, like any browser):
   `python3 scripts/deploy/edge_drill.py RUN`. It writes `evidence/P15/P15-T020/RUN/dns-tls-proxy-drill.json`.
   "API callbacks" are covered by the sign-in binding cookie and the session redirects the probes read. The Java login
   redirect admission is covered by the existing `TestLoginBindingAndRedirectAdmission`.
2. **Internal-CA renewal drill** (VM, after the soak session says clear). On the VM, run `internal_ca.sh` with a renew
   window longer than the leaves' remaining life, so that every leaf is reissued:
   `internal_ca.sh <private dir> 365 400 <CA days>`. The script requires CA days > leaf days + renew days. It also
   reissues the CA itself when the CA would expire inside that sum. So read the current CA's `notAfter` first and choose
   CA days so that only the leaves renew; a CA rotation is a separate, larger drill. Then:
   - `stack.py up`, so services pick up the new leaves;
   - `stack.py verify` passes;
   - the new leaf serials differ from the old ones;
   - the relay and database connections verify against the CA.
   Record the old and new serials and `notAfter` values (never key material).
3. **Invalid origin TLS** (needs R9). Rename the origin certificate and key aside and install a self-signed pair for
   the host, then reload the proxy. Through Cloudflare, `/api/v1/capabilities` and a protected path must answer 526,
   and `http://` must still redirect to `https://`, not serve. Put the originals back by rename, reload, and check that
   `stack.py verify` passes. Measure the outage.
4. **Expiry alert** (needs R8). Until it is switched on, this assertion stays open. It is ready: `certificate_alert.py`, its tests, and
   `certificate-alert.yml`. The drill once it is on: a run with a window longer than the days left must fail and its message must arrive;
   the next ordinary run must pass.

Known from source, to observe in step 1 or fix (staging-gated CHECKPOINT): Martin's DSN uses `sslmode=require`, not
`verify-full`. That is an internal-TLS weakness for the "invalid TLS" assertion; changing it is a product change for its
own review.
