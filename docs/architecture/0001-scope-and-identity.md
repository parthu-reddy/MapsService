# ADR 0001 — Public map, approved editors and arbitrary metadata

**Status:** adopted engineering contract, P00. The user confirmed the audience
and generic metadata; implementation of the main plan is authorised.

The first product serves public map readers and approved editors. Ordinary
authentication or registration does not grant creation, except of the account's
own private saved places (user decision, 23 December 2026). New editable records
start as private drafts. Publishing requires a publisher role and ownership or
a current resource grant permitting both read and publish. Approved-editor
status alone cannot publish another person's content. A resource owner can
grant/revoke its supported permissions. Operator approval/source administration
does not implicitly bypass private resource grants. Roles and actor identity
come from verified server context, never request fields.

Every representation must enforce current visibility and grants: API, tiles,
search, export, history, derived responses and jobs. Revocation is checked at
write commit and sensitive response projection. These are requirements for P05;
P00's executable permission matrix is a contract oracle with trusted fixture
identities and does not implement JWT/session verification or database ACLs.

Metadata uses a typed subject envelope and bounded arbitrary JSON attributes.
Road sections, selected saved-route path revisions and custom-area revisions
remain distinct subjects. Inspection notes, accessibility information, local
names and construction data work through the same optional-template contract.
No contractor/project columns or per-field database migration are required.
Null is retained as a value; removal is a separate explicit patch operation.

A field called `avoid_road`, `cost_factor` or `record_type` inside attributes is
inert data. Supported typed routing controls use their own record, approval,
authority, profile/graph binding and effective-time contract before pathfinding.
Hard road legality overrides preferences. Unsupported required controls return
an explicit error. P02/P09/P10 must establish real engine support.

Core search and hosting usability/administration additions retain their
`hosting_recommendation` origin. Future countries, licensed imagery, advanced
3D, traffic/transit and advanced prefix autocomplete remain unactivated.
The supplemental plan is separate and is not activated by this ADR.

Real publication, moderation and retention policy remains the operator's
G-PUBLICATION-RETENTION gate before public user-content activation.
