# Phase 3 checklist

Pitfalls to read first: CP-045, CP-066, CP-101, CP-111.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P3.1 · Opus** (after P1.3): Write the exact input list per image from the Dockerfiles, compose files and build steps, including build arguments, embedded
      files and generated Go files. Decide what each planted defect must prove.
- [x] **P3.2 · Sonnet** (after P3.1): Write `scripts/deploy/image_inputs.py` and `tests/deploy/test_image_inputs.py`. For every image, changing one file of each input
      kind changes its fingerprint, and changing an unrelated file does not.
- [ ] **P3.3 · Sonnet** (after P3.2): Add `_INPUTS` and `_BUILT` to `scripts/deploy/pins.py` and every pin file, and update its readers and
      `tests/deploy/test_registry.py`.
- [x] **P3.4 · Sonnet** (after P3.1): Write the one local push action (`.github/actions/push-image`) with the same limits and the same single retry on a fresh
      builder. P3.5 replaces the repeated steps with it.
- [ ] **P3.5 · Opus** (after P3.3, P3.4): Make the build jobs conditional and the pins job fail closed. Needs the user's answer to D2 for the refresh age.
- [ ] **P3.6 · Sonnet** (after P3.5): Test the `gate` and pins scripts by running them with stubbed results, as `tests/deploy/test_publish_gate.py` does. Add the
      phase 3 checks and planted defects.
- [ ] **P3.7 · Opus** (after P3.6): Review. Watch one ordinary ship with a Go change and one with a web-only change, and confirm what was built. Commit and record
      lessons.
