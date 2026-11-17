# P10-T025 grant revocation and publication withdrawal

The production-integration branch workflow covers the Java changes for this
procedure. IdentityService and ApiGateway were cloned from the Food Delivery
source repositories into MapsDependenciesClones.nosync and checked out on
`codex/maps-production-integration`. The tested commits are
IdentityService `c649c7e2a2c9e8eda3ee6af1b9d5b08212259239` and ApiGateway
`3b48e0555af816ea3bbbbae3418502382e5a6390`. Their changes are in
[IdentityService PR #4](https://github.com/parthu-reddy/IdentityService/pull/4)
and [ApiGateway PR #3](https://github.com/parthu-reddy/ApiGateway/pull/3).
Maps changes and acceptance evidence are in
[MapsService PR #20](https://github.com/parthu-reddy/MapsService/pull/20).

## Contract and observed behavior

IdentityService issues the usual Maps person credential after OTP. For the
explicitly configured publisher subject it also accepts a privately provisioned
password verifier as a second factor. The signed credential binds the original
factor time to the existing account and session. Current Identity validation
and Go's mTLS adapter both bound that strength to five minutes. Refresh carries
the original factor time. Go's role and resource checks still apply at the
publication transaction. The password file is operator-provisioned mode 0600 or
0640. The review fixture provisions one subject and stages the verifier in its
own volume.

The Gateway accepts only the exact road-record publish/withdraw POST routes.
Go enables them only in the explicitly configured synthetic routing profile.
The separate public native route inspection GET strips authentication headers
at the Gateway and uses the existing TypeScript-independent, published-only
projection. Existing private inspection routes keep their current authentication
and cache contracts. Go rechecks current publication under the resource lock
before returning metadata even when the staged path stays the same.

One composed Chromium run passed both original variants. An OTP-only publisher
and forged role/strength headers could not publish or withdraw. The verified
publisher published a synthetic road note, anonymous and recipient requests
observed it on a real staged native path, and the first identical responses
after withdrawal omitted its ID and content. The public responses were
no-store. The owner retained authorized history and the recipient's protected
history request returned 404. The same run repeated the earlier private replay
matrix. See [verification](withdrawal-verification.json).

## Evidence and review limitations

The earlier [browser sign-in timeout](withdrawal-first-failure.json) remains
recorded with its matching Go request ID. A separate
[fixture run](withdrawal-fixture-retry.json) found the publisher could edit the
section alone. The corrected fixture supplies edit on both the section and its
parent road. The passing run left zero project containers, networks and volumes.

IdentityService local standard Maven tests yielded 276 passes, two opt-in skips
and one `AuditEvent` OpenAPI comparison failure. The same failure and generated
file hash occur on the unchanged integration baseline. IdentityService packaged
and ran successfully. Gateway's 137 local tests, affected Go race tests, browser
type checking and the composed browser suite passed.

The second factor and road publication here are an opt-in review capability.
Combined proof covers the original synthetic P10-T025 scope. Production
publisher enrollment/policy, deployment and the independent P05 machine scope
retain their own requirements.
