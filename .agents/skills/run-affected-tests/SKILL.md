---
name: run-affected-tests
description: Run the tests affected by a change: Python unittest suites, Go packages with the pinned toolchain, and the contract gates.
---

# Run affected tests

```bash
# Python (pytest is not installed; use unittest)
python3 -m unittest discover -s tests/deploy               # or one module: python3 -m unittest tests.deploy.test_ship

# Go, with the repo's pinned toolchain
GO=.tools/go/go1.27.5-darwin-arm64/go/bin/go
GOTOOLCHAIN=local GOCACHE=$PWD/.tools/go-cache GOPATH=$PWD/.tools/go-path GOFLAGS=-mod=readonly $GO test ./internal/<pkg>/...

# Browser tests: prints only the ones this change needs, with their commands
python3 scripts/e2e/tags.py --changed

# Contract gates
make contracts-test
make contracts-check

# Before a ship: the guard, foundation, deploy, contracts and address checks on a clean copy of a commit
python3 scripts/deploy/preflight.py --commit HEAD

# What a ship would build, restart and carry; then what a running or the last ship is doing. Both change nothing.
python3 scripts/deploy/ship.py --plan
python3 scripts/deploy/ship.py --status

# Planted defects: each runs in a disposable copy, so the checkout is not edited
python3 scripts/testing/mutate.py SPEC --out DIR [NAME ...]
```

The preflight sees only committed files, so it finds a test that needs an ignored one. It cannot find Linux-only
failures. `ship.py` runs it first. `ship.py --plan` reads `origin/main` after a fetch, not your uncommitted work.

Pick the affected packages from `git diff --name-only`; list what you chose and why. A new assertion counts only
after it was seen failing with the defect put back, then passing once reverted. Never write end-to-end tests.
Report: commands, pass/fail counts, the first failure verbatim.

## Changes stay local for review

This skill runs commands; it does not change the repository unless a step says so. When a fix is needed, make it in the
working tree only: **never commit, push, stash, reset or switch branches**. Stop and report the diff (`git diff --stat`
plus the reason for each change) so the calling agent or the user reviews it. Other sessions share this checkout; touch
only the files the fix needs.
