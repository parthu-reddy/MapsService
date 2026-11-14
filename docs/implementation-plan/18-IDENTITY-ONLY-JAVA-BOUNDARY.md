# Identity/gateway-only Java boundary — 2 November 2026

**Historical decision.** The [14 November branch workflow](20-MAPS-INTEGRATION-BRANCH-WORKFLOW.md)
supersedes this document's Java owner-only edit restriction and end-stage
scheduling. The Planetiler authorization and independent gate distinctions
still apply.

Direct user instruction: fix Java code unrelated to Java identity/gateway services, and do not block unrelated procedures because of Java. Only the Java identity/gateway services remain with the other agent and at the end.

## Ownership at the 2 November checkpoint

- This Maps agent may implement and test Planetiler map-building profiles, recipes and other Java tooling unrelated to IdentityService/ApiGateway. Maps domain services remain Go and the browser TypeScript.
- IdentityService, ApiGateway and their shared authentication/signing libraries, configuration and running services remain owned by the other Java agent. Do not change those components. Combined protected workflows need their actual supplied contract and evidence.
- A Java runtime/language dependency alone is not an identity/gateway blocker. Name the actual missing identity/session/ingress dependency for any blocked variant. Continue independent public/Maps variants.
- Source-admission and data-quality reviews remain parked by the separate explicit user instruction. Long-running load, soak, stress and capacity validation remains deferred until the final stage. Short affected tests accompany implementation. Source/resource/operator gates and original assertions are retained.

## Active repair and procedure review

Fix the independent India map-profile representation bug and its Go rejection-ledger/archive-QA handling on tiny isolated fixtures first. Preserve the existing archive, original uploads, failed attempts and exact hashes. A tiny repair pass is not proof the existing country archive was rebuilt or that all1816omittedfeatures are recoverable. A country rebuild requires its own measured-resource/source/operator review.

Reassess the47remaining originals against actual identity/gateway dependencies. Existing source, deployment, capacity, review or independent-operator blockers must retain their own names. Do not promote an original merely because its Java-language blocker was removed. Record closure only after every original criterion passes.

This amendment supersedes earlier blanket references to all Java files/services, including the ownership language in amendment17 and the JAVA-COUNTRY-01 handoff. Identity/gateway integration and its combined acceptance remain at the end.

## Verified current result

The independent map-profile fix is implemented and verified in14tiny-nativecases
and9decodedarchives at `evidence/P04/india-display-repair/20261102T082046.173078Z`. Existing whole-feature omission exclusions and
invalid polygon refusal remain; partial omissions allow only named valid layers.
The existing national archive is unchanged and requires a separately measured
rebuild. Review of all47remainingoriginals removed the blanket identity flags
from P06-T017(terrain capability) and P06-T033(viewport budgets); their actual
source/fixture/measurement assertions remain due. Full security P15-T002 now
explicitly names the actual identity/gateway SBOM/trust dependency, while its
independent Maps/Planetiler work may proceed. Exact per-procedure reasons are
in `evidence/P04/india-display-repair/20261102T082046.173078Z/identity-dependency-review.json`; no original is promoted by ownership
reclassification.
