# Current acceptance scope — 27 October 2026

**Current workflow — 14 November 2026:** [Maps cross-repository integration branches](20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md). Implement and test the identity/gateway changes needed by individual Maps procedures. Full load, stress, soak and capacity runs remain part of [final validation](17-DEFERRED-LONG-RUNS-AND-JAVA.md).

Direct user instruction supersedes physical-device requirements in the earlier
plan. Functional acceptance uses supported desktop browsers and Android/iPhone
browser profiles, including touch, DPR, orientation, keyboard, permission and
recovery variants. Record the engine/profile and actual observations; emulation
does not establish device hardware performance.

Physical-device testing is outside the implementation plan and acceptance
counts. Its instructions live only in the separate
[final device checklist](../testing/PHYSICAL-DEVICE-FINAL-CHECKLIST.md), to be used
after the application and Java integration are complete. It does not block
browser acceptance. Retain keyboard, accessible labels, focus, errors and
non-colour feedback in browser acceptance. Hardware sensors, native VoiceOver/
TalkBack, thermal/GPU and actual-device performance are separate final checks.

The immutable original scenario catalogue remains historical source material.
The tracker records effective scope: P14-T015 is wholly physical and excluded
from active acceptance; physical variants in P02-T007, P08-T038, P12-T025,
P12-T029 and P06-T033 move to the separate checklist. All applicable browser,
geometry, ACL, resource-bound and rendering assertions remain required. No
removed physical requirement is marked passed.

Continue independent Maps acceptance and integrate the existing Java
IdentityService/ApiGateway as each combined identity, private-workflow, security
or recovery procedure requires. Physical testing follows separately.

First verify functional application/browser behavior on the current development
machine using measured local limits. Adapt and verify the deployment configuration
after local behavior works. The later deployment target is **4 CPU cores, 24 GB RAM and 200 GB disk**. Traffic
transfer has no quota. These are the target resources, not measured capacity or
permission for paid provisioning. Pin the actual environment/workload before
capacity testing; unlimited transfer does not define requests per second,
concurrency or a latency objective. Use the current regional scope until broader
geography/data/resource admission is established. See the machine-readable
[target](../../config/acceptance-deployment-target.json).

Source rights, actual geography/DEM, deployment correctness, workload evidence
and Java combined acceptance remain explicit. A blocked scenario is unfinished;
fixtures only pass scenarios whose effective procedure permits fixtures.
