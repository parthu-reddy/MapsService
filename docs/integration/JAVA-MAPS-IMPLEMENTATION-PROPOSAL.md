# Java and Maps integration design entry

Current revision 5, 4 November 2026.

Use [the complete current implementation plan](java-identity-gateway/00-IMPLEMENTATION-PLAN.md).
It incorporates the existing CommonLibrary/service-authentication behavior,
current Maps callers, resource grants and the user's Java ownership decisions.
The plan includes routing, relay concurrency, session failure, current authority,
performance and verification in their owning implementation sections.

The Java agent owns IdentityService, ApiGateway and their shared authentication
and signing components. Maps owns its Go/browser adapters and domain
authorization. The next deliverable is a capability assessment followed by a
jointly recorded versioned contract.

The proposed starting design uses an opaque-cookie browser adapter and
authenticated current Java validation with distinct service and human identity.
The Java owner should report supported alternatives through
[the response template](java-identity-gateway/09-JAVA-AGENT-RESPONSE.md).

The full delivery sequence is J0, J1, J2, M1, J3, J4, J5 and M2.
Each stage has explicit inputs, outputs and exit observations in
[the delivery and acceptance plan](java-identity-gateway/08-DELIVERY-AND-ACCEPTANCE-MAPPING.md).
The requirement register retains JAVA-MAPS-01 through JAVA-MAPS-06 traceability
and the 34 detailed IDs.

The earlier implementation proposal and its historical approval wording are
preserved in [the revision baseline](../../evidence/integration/java-plan-rewrite/20261104T041657.273387Z/before/docs/integration/JAVA-MAPS-IMPLEMENTATION-PROPOSAL.md.snapshot).
