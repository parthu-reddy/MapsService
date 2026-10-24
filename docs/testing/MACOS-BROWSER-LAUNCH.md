# macOS launch context for owned test browsers

Observed 21 October 2026. This workspace's pinned Google Chrome for Testing
aborted during macOS `RegisterApplication` when launched inside the restricted
agent execution context. Playwright recorded SIGABRT and EPERM. The macOS report
for PID 8831 at 13:55:35 IST matches the retained failed launch. Subsequent
permitted host launches passed the saved-area browser matrix. The precise OS
failure mechanism remains unconfirmed; this is not evidence of a map-page crash.
See the [diagnostic correlation](../../evidence/P08/acceptance-baseline/20261021T082302.092810Z/browser-launch-diagnosis.json).

For already-authorized isolated local Playwright fixtures on this Mac, use the
platform's permitted host-execution path (`exec_command` with
`sandbox_permissions="require_escalated"`, subject to its review). Do not repeat
the known restricted-context launch merely to rediscover the same abort and OS
notification. Keep `chromiumSandbox: true` and the pinned browser/dependency
versions. This note grants no additional permissions or browser/session access.
If permitted host execution is unavailable, record the environment blocker and
continue independent authorized work.

The runner owns browser launches and temporary profiles. Dismissing an old crash
notification does not require manually reopening its test browser. Preserve the
first failure, correlate process IDs/times, and inspect new crash reports if a
permitted launch fails. Do not silence global macOS crash reporting, change OS
permissions, use a user's browser profile or bypass an access restriction.
