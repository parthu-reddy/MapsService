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
