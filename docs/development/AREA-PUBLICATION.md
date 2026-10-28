# Reviewed complete area publication

This Maps-only composition reuses the existing spatial authority, approval,
MFA, grant, revision, receipt, audit and outbox controls. It issues no accounts,
sessions or identity tokens. Java code is unchanged. The product transport stays
unmounted until the reviewed Java integration and protected-route gates pass.

An approved publisher with current read and publish permission reviews the
**entire saved area document**. The publisher must differ from its latest content
author. Current strong area ETags, actor-scoped idempotency and the frozen
validated source/coverage identity bind the transition. Publication clones the
canonical saved document into an immutable revision and records its exact hash,
content revision and reviewer in one authority transaction. Migration0029 adds
the append-only review table and deferred final-state publication constraint;
unvalidated or unreviewed direct SQL publication remains refused.

Separate metadata records retain separate permissions and explicit publication.
Publishing an area cannot publish a private record or create arbitrary field
ACLs. The anonymous public representation returns the complete reviewed area
and only currently published metadata records bound to the reviewed content
revision. Parent and child locks, checks and projection share one connection.
The response is bounded to2MiB, with existing20-record/256KiB metadata pagination.
It always uses anonymous authority even when an editor cookie is present, and
uses no-store without ETag/304 reuse. Canonical decimal tokens remain strings
inside document_json rather than round-tripping through browser binary64.

An explicit withdrawal, content edit, accepted repair or archive removes current
public area state atomically. Restore does not republish. Historical content and
reviews remain immutable and require current private history permission.
Replaying an earlier publish receipt under current permission returns the old
receipt; it does not reapply publication after a later withdrawal. Withdrawal
prevents authorization of new public responses after its effective commit. It
cannot retract bytes already sent or explicit independent metadata publication.

The saved-area studio offers Publish saved area, Withdraw saved area and Preview
published area when the composition supplies a publication state. Those actions
operate on the saved revision and retain unsaved edits. The preview fetch omits
credentials and checks exact area/revision/document identity. Older compositions
omit the publication field and retain their existing save/editor controls.

Reusable local verification:

```sh
python3 scripts/arearevisions/probe.py --browser \
  --archive-report evidence/P06/archive-runs/20261027T075945.870167Z/build-a/report.json
```

The owning runner reuses the area/schema/geometry/revision fixture and a separate
publication test binary to avoid an areas/metadata import cycle. It runs seven
publication contracts, all retained original native cases, actual database and
process restart, and five browser profiles at root and /maps-service/. The
publication browser test reuses the existing saved-area helpers; its separate
configuration is required for its distinct fixed-publisher fixture. Existing
save/edit acceptance does not depend on that fixture. These are tiny synthetic,
fixed-principal local proofs, not Java authentication, admitted India geography,
physical-device, deployed or production acceptance.

Wire candidate: contracts/openapi/area-publication-candidate-v1.json.
Java change requests: docs/integration/JAVA-CHANGE-REQUIREMENTS.md.
