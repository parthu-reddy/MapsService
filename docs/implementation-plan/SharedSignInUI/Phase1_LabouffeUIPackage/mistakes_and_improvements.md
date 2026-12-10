# Phase 1: mistakes and improvements

Recorded 10 December 2026, from events observed while doing the work.

## Mistakes

1. **A package-local `npm install` duplicated React.** The first package design gave it its own lockfile and
   devDependencies. Installing them made a second React and csstype, and 802 of 1790 labouffe tests failed.
   Fix: the package builds with the root toolchain and has no install of its own. Recorded as CP-103.
2. **A test was written against an uncontrolled input.** The first `SignInSheet` test typed into the required
   phone field while the model held `phoneNumber: ''`. jsdom's form validation then blocked the submit. The test
   was split so that the submit case holds a valid number.
3. **The moved-test mapping was too broad.** Mapping whole directories (`src/shared/ui/action/` and others) also
   matched tests that stayed where they were, and reported 50 tests as "missing". The mapping is now built from
   `git diff -M` renames, one file at a time.
4. **`.gitignore` ignores `*.mjs`.** `scripts/scope-preflight.mjs` was not staged. The repository's existing
   build scripts are tracked by force-add, so this one was too. Check the staged list against the intended
   new files before committing.
5. **The UIRedesign gates hard-code file paths.** Three of their checks fail after any move. The fix
   landed in RandomDocuments as `5131cdd`: the gates now scan the package itself, not fixed paths.

## Improvements kept

- `vitest_outcomes.py` compares outcomes test by test against the baseline (1786 of 1786 kept).
- Both arms of `boundary.test.ts`, and every structural validator check, were seen failing before they were
  trusted.
- A clean `git archive` build of the committed tree gives the same dist digest as the working build.
