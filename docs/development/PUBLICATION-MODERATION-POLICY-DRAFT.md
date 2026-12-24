# Publication, moderation, correction and retention policy — DRAFT, not adopted

Status: **draft for the user's review (27 November 2026).** Nothing here is adopted. P15-T023 needs an
operator-adopted policy (gate `G-PUBLICATION-RETENTION`). Until the user adopts this text or an edited version,
P15-T023 stays open and publication remains gated.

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

## Decisions the user needs to make

1. Adopt the author-cannot-self-publish rule in §1.
2. Adopt the provenance label in §2.
3. Adopt the report, triage and dispute flow in §4, including the 7-day triage target.
4. Adopt the retention periods in §6.

## Recommended answer (25 December 2026)

**Adopt all four as written, and keep publishing closed until the parts marked gap are built.** The live site's permission
records were empty on 24 December, so waiting costs nobody anything. Order of building: the second-person rule, the "editor-entered, unverified" label, reports and disputes, then the
deletion jobs. The first two alone would allow a small trial with people you know; the check P15-T023 needs all of them.

If a second publisher is not available, the second-person rule cannot work: then say so, and the rule becomes "the author may publish, and the
record says that nobody else reviewed it".
