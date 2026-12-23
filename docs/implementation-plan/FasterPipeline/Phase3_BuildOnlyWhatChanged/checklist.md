# Phase 3 checklist

Pitfalls to read first: CP-045, CP-066, CP-101, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P3.1 · Opus** (after P1.3): Write the exact input list per image from the Dockerfiles, compose files and build steps, including build arguments, embedded
      files and generated Go files. Decide what each planted defect must prove.
- [x] **P3.2 · Sonnet** (after P3.1): Write `scripts/deploy/image_inputs.py` and `tests/deploy/test_image_inputs.py`. For every image, changing one file of each input
      kind changes its fingerprint, and changing an unrelated file does not.
- [x] **P3.3 · Sonnet** (after P3.2): Add `_INPUTS` and `_BUILT` to `scripts/deploy/pins.py` and every pin file, and update its readers and
      `tests/deploy/test_registry.py`.
      A pin also has `_COMMIT`, the MapsService commit its fingerprint was computed from, because the sources of `gateway` and `martin` do not name one. The pins were filled from
      publish run 51199575302 (`cc3bb479e`). A rollback now goes to the last pin with another digest, and refuses one without these fields.
- [x] **P3.4 · Sonnet** (after P3.1): Write the one local push action (`.github/actions/push-image`) with the same limits and the same single retry on a fresh
      builder. P3.5 replaces the repeated steps with it.
- [x] **P3.5 · Opus** (after P3.3, P3.4): Make the build jobs conditional and the pins job fail closed. D2: 7 days, accepted by the user on 23 December.
      Built 23 December: `scripts/deploy/publish_plan.py`, the workflow (about 730 lines to 340) and `ship.py`, which now judges the pins instead of whether `main` moved.
      21 planted defects are caught. First run on GitHub, 23 December: publish 51213855266 for `8080496b7` built `tools`, `public` and `release`, exactly the images the change
      reaches, and left 11 pins alone. 199 s against 300 s. The pins were written after 102 s; the ship still waits for `cleanup` (94 s). Not run yet: `gateway`, `mirror`, `join`
      and a refresh. P3.7 still needs a web-only ship.
- [x] **P3.6 · Sonnet** (after P3.5): Test the `gate` and pins scripts by running them with stubbed results, as `tests/deploy/test_publish_gate.py` does. Add the
      phase 3 checks and planted defects.
      Built 23 December: the five checks in `scripts/testing/pipeline_checks.py`, class `WorkflowScripts` in `tests/deploy/test_registry.py` (the Java, mirror, join and hand-over
      scripts run by bash, which jobs a refresh starts, and what joins the jobs), and 47 planted defects in `tests/deploy/mutations/pipeline3.json`. `phase3 --run 51213855266`
      passes all five checks. All 47 defects are caught, and so are those of `publish_plan.json` (21), `image_inputs.json` (6), `pins.json` (12) and `publish_gate.json` (2).
- [x] **P3.7 · Opus** (after P3.6): Review. Watch one ordinary ship with a Go change and one with a web-only change, and confirm what was built. Commit and record
      lessons.
      Review done 23 December. Eleven defects of the reviewer's own: four were caught, one changes nothing, and six in what joins the jobs survived until tests were added (CP-136).
      The Go ship counts: run 51213855266 for `8080496b7` built `tools`, `public` and `release`, the three images whose inputs changed, and its pins commit `34333d1a0` changed only
      those three files. `pipeline_checks.py phase3` worked both out again from the commit. Ship receipt: `20261223T010809Z-ship.json`, passed, 698 s.
      The web-only ship, 23 December: `8fbb93fc1` (three web files and their test), publish run 51226638263. It built no image, made no pins commit and left all 14 pins as they were;
      `pipeline_checks.py phase3` passes all five checks on it. Ship receipt: `20261223T022425Z-ship.json`, passed, 589 s.
