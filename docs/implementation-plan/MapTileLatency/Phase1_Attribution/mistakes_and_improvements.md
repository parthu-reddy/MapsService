# Phase 1 lessons (local part, 22 December 2026)

The phase is not finished: the deploy, the measured run and the decision are still open.

- **A change that splits a line breaks mutation specs.** Four planted defects in the two `admission_mutations.json`
  files matched on text the new timing lines now sit inside. Nothing fails until someone runs the spec. After editing a
  guarded file, count every spec's `old` text in it before committing.
- **Two specs were already stale before this work** and are not fixed here: `public_preflight_reads_martin`
  (`tests/deploy/mutations/phase9.json`) and `stage_label_not_substituted`
  (`tests/performance/mutations/p14_t006.json`). A test that checks every spec's `old` text would catch both.
- **A test that builds a struct by hand misses new fields.** `TestPublicLiveBoundary` builds `Hosting` without `New`
  and panicked on the new `times` field.
- **A made-up counter must only grow.** The first tool test made a CPU counter that could go backwards and divided by
  zero. The fault was in the fixture, not the tool.
- **The Martin timer sits inside `fetchTile`**, not around `nationalTile`, which also decodes.
- **V1 as written starts five tool processes at once.** It was run one at a time, with the same assertions, because
  another session on this Mac was running timing-sensitive tests.
- **The public record costs four clock reads, not two:** two for the handler and two for the Martin read.
- **A planted defect survived.** Nothing tested a role with several containers where one has no pressure reading, which is
  how the ten generator shards can look. A test for that case was added and the defect then failed it.
