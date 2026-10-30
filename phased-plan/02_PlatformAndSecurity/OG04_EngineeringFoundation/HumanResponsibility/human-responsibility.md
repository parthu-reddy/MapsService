# OG04 — Human responsibilities

## Browser access: resolved

The user authorised local testing, confirmed the enabled setting and supplied a
screenshot. Native IAB interaction subsequently worked. The user then explicitly
requested isolated automated E2E, which now runs with project-owned browsers and
fixtures. No repeated toggle, app restart, browser reset or full CDP action is
requested. Earlier access failures remain under `evidence/P03/browser-access/`.

Foundation rendered UI checks remain agent-owned validation work. A successful
editor/map test does not accept the foundation UI. The agent should extend the
existing `tests/e2e/` harness and preserve independent results. Current local
foundation preview is `http://127.0.0.1:8784/`, with edge on 8780.

## Resources and later actions

No current human resource is needed for continued foundation implementation.
Put specifically requested future resources under `resources/`; the agent must
record original/copy SHA-256, receipt and validation separately in
[checklist.md](checklist.md). Never put credentials here. Production domain,
DNS/TLS and deployment actions remain later operator work, with concrete steps
prepared before any request. Physical-device evidence is separately owned by
OG03 and later P12 compatibility acceptance.

Screenshot receipt and preservation are recorded once in
[OG03's checklist](../../../01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/HumanResponsibility/checklist.md).


## 29 October 2026 — macOS permission for build-completion cleanup

The user approved automated cleanup. Code,39existing/extendedmaintenancechecks and real native event-to-retirement/cancellation pass. Background login startup is separately waiting on an actual macOS Documents-folder prompt for maps-build-watch (tccd AUTHREQ_PROMPTING, kTCCServiceSystemPolicyDocumentsFolder). This is an OS permission, not another project build approval.

Action: click Allow in the macOS prompt for maps-build-watch accessing Documents, then tell the agent it was allowed. If no prompt is visible, report that fact; do not disable protections or grant broad Full Disk Access. Required output: user confirmation and a fresh running watcher heartbeat, followed by an exact owned child audit receipt. Agent will verify these before marking activation complete. This blocks only unattended cleanup startup, not the live map or authorized manual cleanup. Exact sample/log classification and failed install: `evidence/maintenance/unused-data-cleanup/20261029T024944.135340Z/os-startup-gate.json`. Status: user automation authorization provided; OS access/activation still missing.


**Resolved by operator choice — 29 October 2026:** The user chose “Leave automatic startup disabled”. No Documents-folder permission action is currently required. The job and its startup plist were removed and no watcher process remains. This closes the pending human startup decision by keeping automation disabled, without claiming OS access was granted or unattended activation passed. Manual cleanup remains authorized and available. Receipt: `evidence/maintenance/build-watch-disable/20261029T031922.831675Z/report.json`.
