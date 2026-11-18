# Portable PR 25 verification fixture

The user authorized using the best available verification approach after the
original macOS review host could not be reached. Build an isolated equivalent
from source in this workspace; do not infer a full-stack pass from existing CI.

## Scope and preflight

Targets remain the nine P05/P03 procedures in the submitted batch. Preserve
their actor matrix, actual Java authority, mTLS, current grant decisions,
native persistence, independent sentinel, outages, rotation and Chromium
assertions. Existing evidence stays immutable.

Reuse the existing local Identity stack, production compose definitions,
synthetic fixture generators and P05/P03 browser assertions. Adapt platform
and source preparation only; do not replace Java with a mock, skip shared
actors, or lower any original assertions.

Dependency clones and private Maven/tool caches belong under the Git-ignored
`.tools/MapsDependenciesClones.nosync` on this Linux host. That is the platform
equivalent of the original machine's `.nosync` clone directory, not a change
to its historical receipt paths. Generated assets stay out of Git/deployment.
Use exact submitting Identity/Gateway source commits and record new artifact
digests; architecture-specific binaries cannot reuse the Mac fixture's hashes.

Build dependencies serially where memory is material. Start with tiny synthetic
inputs. Expect an initial cold Java/native/browser setup, followed by the
existing bounded serial browser groups (historically about 25–40 minutes).
Record first failures separately and reuse exact-current completed checks.

Applicable prevention rules: CP-001/002/006/009/018/023/033/045/046/048/050/051.
No new original acceptance credit exists until the actual composed assertions
pass and their source-bound evidence is reviewed.

## Handoff: testing stopped at the user's request

The user requested code changes and handoff only; another agent will test.
Do not describe these final changes as tested, or merge either PR on old CI.
The review branch is `review/pr-25-backend`; draft PR 26 targets PR 25's
`codex/maps-p05-p03-nine` branch. Neither PR has been merged.

The equivalent Linux fixture was provisioned, including actual pinned Java
Identity/Gateway, TLS/mTLS, native PostGIS/Martin/Valhalla, and trusted Chromium.
Generated inputs and synthetic credentials remain under ignored `.tools`;
they are not available merely by cloning the Git branch. Do not print or
commit those credentials. Do not rerun actor/domain preparation over the
existing owned stack. Fixture services and volumes have been preserved.

### Recorded results, not final acceptance

- `evidence/integration/java-identity/browser/20261118T035253.570430Z`:
  setup failed on area creation with 401; cause remains unresolved.
- `evidence/integration/java-identity/browser/20261118T035820.661656Z`:
  standalone P05-T005 passed.
- `evidence/integration/java-identity/browser/20261118T040047.937789Z`:
  P05-T005/T006/T007 passed; T008 stopped on OTP 429; T013/T027 skipped.
  P05-T009 and P03-T008/T010 were not run.

The last failure was a test isolation defect: setup uses six authentications,
T005/T006/T007 use five, and T008 needs seven. Every authentication spends
two requests from the Gateway's real-client 30/hour OTP/login bucket.
After four T008 variants, 30 requests were spent; the next OTP was refused.
The completed variants were unknown_kid, untrusted_key, alg_none and alg_hs256.
The jku/x5u/jwk assertions did not complete.

### Changed runner usage (not executed after this edit)

`browser.py` now requires one exact procedure and an explicit fresh client.
It reserves each address for an hour, including failed attempts, and refuses
broad selections. Production limits, assertions and fail-closed handling
remain unchanged. Browser contexts alone do not isolate client quotas.

Example for the testing agent, **not a command run during this handoff**:

```sh
GOSUMDB=sum.golang.org python3 scripts/testing/pr25_fixture/browser.py \
  --procedure P05-T008 --client-ip 172.30.249.120 --budget-seconds 1200
```

Use a different unused address (100–199) for every subsequent procedure.
Addresses 100, 101 and 110 were used in earlier runs before lease tracking.
The new runner does not reconstruct their historical reservations.
Do not combine the nine procedures behind one browser client, raise Gateway
limits, mask 429s, or regenerate acceptance receipts from partial passes.

Remaining verification belongs to the testing agent: rerun all nine original
procedures in isolated selections, investigate any recurrence of the earlier
setup 401, check the final Go/fixture changes and current hosted CI, and review
source-bound evidence. Only then consider merging PR 26 into PR 25 followed
by PR 25 into main. No production changes or dependency-repository merges
were authorized by this handoff.
