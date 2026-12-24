# Publication, moderation, correction and retention policy: adopted, not built; publishing is closed

Status: **adopted by the user on 25 December 2026, with publishing kept closed until the missing parts are built**
([INPUT-DECISIONS.md](INPUT-DECISIONS.md)). The parts under "Not yet accepted" were not told to the user and are still proposals. The gate
`G-PUBLICATION-RETENTION` and P15-T023 stay open until everything is built and checked.

**How it is closed:** the edge serves the route that publishes a note only when the areas configuration sets `record_publication`
(`internal/edge/areas.go`). The server's configuration never sets it, and every deploy compares that file with its exact expected text. Withdrawing
stays open. The route for road notes has the same switch (`reviewed_road_publication`), and the server has no such configuration. Only local test stacks set them.

The "current behaviour" notes come from source on `main` `6f69fbf59` (`internal/metadata/lifecycle.go`,
`docs/development/PERMISSIONS.md`). A row marked **gap** needs implementation after adoption, before P15-T023 can
pass.

## 1. Roles (current, kept)

- **Editors** (approved) create private drafts and edit their own records or records granted to them for editing.
- **Publishers** (approved, signed in with MFA) publish and withdraw. They must own the record or hold both read and
  publish grants. An editor's `publish` grant never creates publication scope: the publisher role is still required.
- **Operators** have no implicit access to private content and cannot bypass the publisher role.
- Draft rule: **a publisher may not publish a record they authored.** A second person reviews it. (**gap**: today an
  MFA publisher who owns a record may publish it.)

## 2. Publication

- Every publish and withdraw carries a reason and the expected revision (current behaviour: `Publish`/`Withdraw`
  require `reason` and `expected`).
- Draft rule: a published record shows its provenance as entered: **"editor-entered, unverified"** unless a publisher
  attaches a source reference. Nothing is labelled "official" or "verified" unless it has an admitted source under
  the existing source gates. (**gap**: no provenance label is projected on the public read today.)
- Public reads expose only the declared public fields of the current published revision (current behaviour:
  `PublicRecord`).

## 3. Correction

- A correction is a new revision with a reason. Earlier revisions stay in history (current behaviour: append-only
  revisions, `History`).
- A correction to a published record is private until a publisher publishes the new revision. The previously
  published revision stays public until then, unless it is withdrawn.

## 4. Reports and disputes (draft — all **gap**)

- Anyone may report a published record through a bounded public form. A report stores the record ID, revision, a
  reason category and optional bounded text, with no reporter identity beyond a rate-limit key.
- A publisher other than the record's author triages a report within 7 days. Outcomes: no action, correction, or
  withdrawal, each with a reason.
- A withdrawal for a credible safety or privacy report happens first and is reviewed afterwards.
- A dispute of a triage outcome goes to a different publisher. Their decision is final for that revision.

## 5. Withdrawal

- Withdrawal removes the record from every public projection on the next read: public read, route enrichment and
  exports (current behaviour, proved by XC-T002 and P10-T025).
- History keeps the revision and the reason. History stays private to the owner and grantees.

## 6. Retention and deletion (draft)

| Data | Retention | Gap |
|---|---|---|
| Current and historical revisions of active records | While the record exists | — |
| Withdrawn records | 1 year after withdrawal, then deleted with their history unless a dispute is open | **gap**: no purge exists |
| Owner-requested deletion of a private draft | Deleted within 30 days, including history | **gap** |
| Reports | 1 year after the triage outcome | **gap** |
| Audit journal entries (operation, random ID, hashed actor, revision, time; no payload) | 2 years | **gap**: no expiry job |
| Backups | Follow the same deletions. A restore re-applies deletions recorded after the backup before protected serving opens (the recovery fence, as for lost revocations) | **gap** |

## 7. How P15-T023 would check this after adoption

On the owned stack, with separate editor and publisher actors: publish, correct, report and withdraw records. Check
each projection (public read, enrichment, export, history, audit) and a restored backup against the adopted rules.
Confirm that an editor-entered record is never labelled official or verified, and that publication stays refused
while any adopted rule is unimplemented.

## Not yet accepted

The user was told "adopt the drafted policy, and keep publishing closed until its missing parts are built", not these consequences:

1. **Deletion of data (§6):** a withdrawn record and its history after 1 year; a private draft and its history within 30 days of the owner's request;
   reports after 1 year; audit entries after 2 years. Backups follow. Recommended: accept, as nothing is deleted before publishing opens.
2. **A second publisher (§1):** the author may not publish their own record, so the user needs another person with that role. Without one, the
   rule becomes "the author may publish, and the record says that nobody else reviewed it".
3. **A duty to answer reports within 7 days (§4),** and another publisher again for a dispute.
4. **A public form through which anybody can report a record (§4).**

## What has to be built

| Part | Size | Contents |
|---|---|---|
| Second person | Small | One rule in the publish step for areas and roads, its refusal, tests |
| "Editor-entered, unverified" | Small | A label on the public answers and in the page, with the source when a publisher gives one |
| Reports and disputes | Large | New tables, the public form with a rate limit, a list for publishers, outcomes with reasons, the 7-day mark, the page for it |
| Deletion | Large | Daily jobs for withdrawn records, requested drafts, reports and audit entries; the owner's request itself |
| Backups | Medium | Applying recorded deletions again after a restore, before private features open |

The first two can go together. The check P15-T023 needs all five, then one run on the owned stack. Opening means setting `record_publication` in the
server's configuration and in `private_features_check.py`, in a commit of its own.
