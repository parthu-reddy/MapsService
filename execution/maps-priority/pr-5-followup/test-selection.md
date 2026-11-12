CP-001, CP-002, CP-006, CP-009, CP-010, CP-018, CP-023, CP-033 and CP-044 apply.
The existing road projection tests cover manual access denial, revocation, stale
manual reads, pending save recovery and style/pixel lifecycle. A separate
normal reload scenario is needed for the newly added automatic restore path,
which is otherwise bypassed by the fixture's query string. The test will cover
successful reauthorisation, cancellation while the restore read is pending,
and denial on a subsequent reload. Preserve the original red, then run the
owning road and shared session/browser checks with the final source. Reuse the
same pinned component fixture across Chromium, Firefox and WebKit. Run the
foundation gate once and rebuild/replay affected real-Java product journeys
with the existing owned harness if its fixtures remain available. Native Go
binaries have no changed inputs relative to PR #5's prior scoped native check.
The new aggregate claims are audited against actual artifacts without
running the four recorders. Several contain writes to canonical evidence and
one targets shared localhost; use the owning runners instead.
