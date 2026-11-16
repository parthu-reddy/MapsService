# Nine original P05 procedures after Maps PR #18

> Submitted assessment retained for history. [PR #19 review](../pr-19-review/DECISIONS.md) controls current acceptance status.

Baseline: Maps main `2bef195e`, 426/507 scoped, 87/168 delivery, 81 open.
Result: P05-T001, T003, T010, T012, T014, T015, T017, T021 and T025 passed
from one owned run on identical inputs. The ledger is 435/507 scoped, 96/168
delivery, 72 open ([finish](finish.json), [verification](VERIFICATION.json)).

## Compositions

- Java IdentityService `0a22ab27`, ApiGateway `9dfb3140` (each built from its
  clean head with its own Dockerfile) and branch-built Go edge/public behind
  Caddy, with pinned Chromium: session, cookie, ingress and every protected
  product path for all nine procedures.
- `make delivery-test` (`TestNativeRepresentationPermissions`): the MFA
  publisher and the executing scoped machine client of precondition 0.

## Findings

No Go or Java product defect blocked an original assertion. Eight retained
failed runs were test or harness assumptions, each corrected from the source:

- ApiGateway refuses a Bearer token on a person route with
  `400 MIXED_CREDENTIAL_REFUSED` before Go.
- The production Caddyfile sends only `/api`, `/terrain` and 64-hex release
  paths to the Gateway; other guesses get the web app HTML, never tiles.
- Martin's `public_fixture` requires exactly `?revision=N`; without it the
  function refuses inside the private network.
- All browser contexts share one client address, so the Gateway's private
  limit (30/s) applies to the whole actor matrix; the shared group is paced.
- The owned harness must copy each service login's inherit flag from the
  source stack (`fixture_martin` inherits `maps_martin`).
- Job status is metadata only; export artefacts are bound to the resource
  epoch, so the owner's earlier artefact is withdrawn after a grant change.

One observation stays open: the first final run's T025 had a protected outage
read exceed 6 s although the edge logged its 503. The diagnostic and recorded
runs measured 2.0 s, matching the edge's 2 s Java call limit. Its cause is
unverified; outage reads now record per-request latency.

XC-T021 remains open in the previous batch with P05-T018/T019/T020.
