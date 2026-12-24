# Current resource permissions

P05-W02 is a Go spatial-domain authority primitive. `make permissions-test`
runs independent policy cases and actual OIDC/BFF + PostgreSQL native tests.
The test HTTP adapter and tiny non-geographic documents exist only in an owned
disposable fixture. No product API, geometry editor, public tile source or real
publication is enabled by this package. Rendered domain journeys belong to the
owning UI integrations. Existing login browser tests remain separate.

`identity.BFF.Resolve` returns an opaque principal from a current opaque cookie;
issuer, subject, verified MFA and expiry come from server session state. Resolve
on every request; never construct identity from request roles, email, IDs or
provider role claims. `access.Identity` is a trusted in-process Go interface;
it is not a network authentication or edge-to-service delegation mechanism.
P05-W03 must supply that boundary before mounting any domain route.

Migration 0005 adds spatial actor/resource authorities, resource grants and a
minimal append-only permission journal. Existing migrations remain unchanged.
Actor identity is the exact issuer plus opaque subject. Authentication never
approves an actor. A database operator supplies approvals and roles through its
separate controlled provisioning path; `maps_spatial` can read and lock actors
but cannot change approval, role, active state or epoch. No production actor
approvals or publication policy are supplied in this continuation.

Saved places are the one exception to editor-only creation (user decision,
23 December 2026, migration 0036): any active account creates and edits its own `place`, whatever
its role, and nobody can grant or publish one. The first successful save adds an
unknown account as an unapproved viewer, in the same transaction. `maps_spatial`
may insert only issuer and subject, so role, approval and active state take their
defaults. An existing row is never changed: a blocked account stays blocked.

Approved editors create private drafts; ownership is derived from the principal.
An editor can edit own or explicitly edit-granted records. Viewers may read or
export explicitly granted records but grants do not approve them as editors.
Only an approved MFA publisher can publish/withdraw, with ownership or both
read and publish grants. Editors cannot delegate publication scope by granting
`publish`; the separate role is still mandatory. Owners with current editor
scope manage supported grants; grantees cannot delegate. Operators have no
implicit private-content or publisher bypass. Unknown actions deny.

Each transaction locks current actor authority, then the resource. Protected
reads hold a shared resource lock; edits, grant changes and publication use an
exclusive row lock. Mutations check the domain revision after permission and
hold the locks through the domain callback, epoch update, redacted journal and
commit. Thus a revoke that wins the lock denies a waiting edit; a committed edit
that wins first remains retained. Approvals/active state are locked through
commit, and principal expiry is checked again before commit. Lock and statement
timeouts bound blocked SQL; the caller must also supply a bounded context.

`Effect` is a trusted domain transaction callback, never user-supplied code.
It must use the provided transaction, buffer responses, avoid external effects,
and select only the declared public fields for public reads. A failed callback
rolls back both domain and authority effects. Resource revision changes on
content/publication writes; epoch also changes on grant/revoke. Denied resource
and missing resource share `ErrNotFound`; unauthenticated writes return
`ErrUnauthenticated`. The serving adapter maps these to its typed API errors.

The minimal journal records operation, random resource ID, issuer+subject hash,
revision/epoch and timestamp with no domain payload, tokens or credentials.
It is transactional, not the idempotent outbox/audit system required by W04.
General CSRF/CORS/rate/body controls, alternate representations, jobs/machine
clients, session-revocation races, recovery fencing and client clearing remain
with W03–W05/P13. Restored deployments must keep protected serving closed until
the architecture's recovery reconciliation gate; this library does not open it.
Real publication still requires G-PUBLICATION-RETENTION and owning source gates; until then the edge does not serve
the publishing route (`record_publication`, `internal/privateareas/config.go`).
