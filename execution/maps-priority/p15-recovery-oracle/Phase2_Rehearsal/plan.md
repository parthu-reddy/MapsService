# Phase 2 — one bounded rehearsal on staging (engineering evidence, not a run of record)

Purpose: run every real remote script once before the run of record (CP-115), fill `bounds.json` `public_paths`, and
measure what Phase 3 depends on: the restore time and K1 (whether pre-loss sessions are still alive in Variant B).

It runs the Phase 3 sequence end to end with two differences: the RUN is labelled in its checklist line as a
rehearsal, and step 13 does not wait for the 900 s session window (the recorder's session gate is then expected to
fail, and that failure is not a result). A rehearsal never becomes the run of record, whatever it shows.

Preconditions: the P14-T007 soak session has said the VM is clear; R7 confirmed (18 Dec 2026). No user decision is needed for the
rehearsal itself: it destroys only Maps-owned data written after its own dump, on staging (H7).
