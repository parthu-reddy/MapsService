# Phase 4 checklist

- [x] FoodDeliveryAppUI commit `fee3743` pushed to `codex/maps-production-integration`. PR https://github.com/parthu-reddy/FoodDeliveryAppUI/pull/7 opened, with a top-level comment for the push. The PR reports no CI checks; the repository runs none on this branch.
- [x] The Maps pin names `fee3743c8db024053da13a53c839f2d8ca570814`; `git branch -r --contains` lists `origin/codex/maps-production-integration`.
- [x] The user approved on 10 December 2026: "PR you provided is merged, you can proceed and complete this work", then "test things properly and deploy".
- [ ] After the user approves shipping, run `ship.py` and record its result. The first foundation run also shows whether `CHECKOUT_TOKEN` can read FoodDeliveryAppUI, and whether the Linux build reproduces digest `beaaaf58…`.
- [x] `mistakes_and_improvements.md` recorded for Phases 1 to 3. CP-103 and CP-104 added to COMMON-PITFALLS.
- [x] PR #7 merged as `dadcacea7a7f0831e59ee04c5d0caa915cbc3ef7` (on `origin/main`). The merge also includes `1bb0a71`, which only adds `Input.test.tsx`. Re-pinned to `dadcace`; digest `37b82f8d…` (it differs from `beaaaf58…` only through the stamped `labouffeUiCommit`). Rebuilt, then `npm ci`; `check` verified.
- [x] On the final pin: `tests/map` 84/84; `tests/foundation` OK; `tests/deploy` 214 OK (2 skipped); web build; `tests/e2e` typecheck; `repository_guard`; validators phase1 (against the merged tree), phase2 and phase3 all pass.
- [ ] Follow-up, needs the user's OK: apply `Phase1_LabouffeUIPackage/uiredesign-gates-paths.patch` in RandomDocuments.
