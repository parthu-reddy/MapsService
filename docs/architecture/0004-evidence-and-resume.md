# ADR 0004 — Evidence, state and safe resume

**Status:** adopted P00 evidence and task-state contract.

Work IDs and their dependency graph remain stable across folder moves.
The main tracker owns main-plan work states; the supplemental tracker stays
separate. All completed work must cite actual scoped evidence, commands,
input/artifact hashes, UTC time, limitations and failed as well as passing runs.
Missing, changed or escaped evidence cannot satisfy completion. Changed inputs
reopen the affected checks; an unrelated previous green result is insufficient.

Contract tests are distinguished from application service, actual-source,
engine, browser, staging and production acceptance. P00 can complete its
requirements/decision deliverables while every future application test remains
unexecuted. A source passes production admission only when acquisition,
provenance, permission and quality have actual evidence. Labelled synthetic
development remains possible while that gate is open.

On interruption record current work, failed checks, blockers, active release
and next safe action. Reading a checkpoint has no reset or deletion side
effect. An action count never authorises dropping containers, volumes or data.
Store immutable run evidence under a unique UTC run ID. Stable case/task
manifest paths can point to the latest accepted run while older runs remain.

Create each unit's mistakes file only after its actual implementation and
required acceptance complete. Use observed mistakes/near misses, causes,
impact, fixes, verification and prevention. A documented human responsibility
may exist earlier whenever that phase needs external input; it is not a
completed lesson or a fabricated pass. Validation tools must allow that file
and preserve implementation progress when regenerating documents.

Unresolved operator/source facts are listed in the blocker ledger with the
affected work, safe local default, responsible party and required evidence.
Human steps live in that specific phase's `human-responsibility.md`.
