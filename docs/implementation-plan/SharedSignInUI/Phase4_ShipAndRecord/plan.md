# Phase 4: ship and record

1. **FoodDeliveryAppUI.**
   - Commit on `codex/maps-production-integration`, with a detailed body.
   - Push, open or update the PR, and add a top-level conversation comment per push that explains
     each new commit and the tested versions (AGENTS.md).
   - The Java agent reviews it. A default-branch merge follows that repository's own authority.
   - If the merge produces a new commit (a squash or a merge commit), re-pin Maps to the merged
     commit with `labouffe_ui.py pin --commit` before relying on it long term (CP-086).
2. **MapsService.** Ask the user before committing. Commit only this work's files. Other sessions'
   working-tree changes stay as they are. Never stash, reset or switch branches.
3. **Deploy.** Only after the user approves shipping: `python3 scripts/deploy/ship.py`. Ship
   requires main's foundation checks to pass. The first foundation run with the FoodDeliveryAppUI
   checkout also proves whether `CHECKOUT_TOKEN` can read FoodDeliveryAppUI.
4. **Records.**
   - Phase checklists and a `mistakes_and_improvements.md` in each finished phase folder.
   - New reusable pitfalls in `docs/development/COMMON-PITFALLS.md`.
   - The handoff in `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`, if it needs a line.
