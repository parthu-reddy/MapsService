# Phase 2 validation (programmatic)

`GO=.tools/go/go1.27.5-darwin-arm64/go/bin/go; GOTOOLCHAIN=local GOFLAGS=-mod=readonly $GO test ./internal/routinggraph ./internal/countryrouting ./internal/nationalrelease`

A fake Valhalla (`httptest.Server`) counts requests per endpoint. Each test was seen red before the change.

1. `TestCountryDirectionsChecksReadinessOncePerRequest`: a request whose first path is denied twice then allowed makes
   exactly one `/status` and one canary `/route`, three `/route` attempts and three `/trace_attributes`.
2. `TestCountryDirectionsRetryBudgetUnchanged`: a path denied on every attempt stops after four attempts with
   `ErrRouteAccess`.
3. `TestStableReusesPassedSweepForOneSecond` (countryrouting): a fake clock; two calls within 1 s make one sweep; a call
   after 1 s sweeps again; a replaced pinned file fails within the next sweep; a failed sweep is not reused.
4. `TestCountryPoolAdmitsTwoAndBoundsWaiting`: with the fake engine holding requests, two route operations run at once,
   a third waits and succeeds when one finishes within 250 ms, and a third that cannot get a slot within 250 ms returns
   `ErrBusy`; `QueueSnapshot` reports capacity 2 and the waiter.
5. `TestCountryDirectionsLogsAttemptsWithoutLocations`: the log record has attempts/denied/elapsed/error_kind and no
   coordinate or way id strings.
6. Existing `TestDirectionsNativeProtocolAndGuards`, `TestSourceAvoidPreservesHardRulesAndExactNativeIdentity`,
   `TestCountryBudgetPreservesRegionalLimitsAndQuantizationBoundary`, `TestPoolProtocolFailuresCancellationAndPinnedContext`
   still pass unchanged.
