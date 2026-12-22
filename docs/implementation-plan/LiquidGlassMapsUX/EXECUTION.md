# Who does what

Written 22 December 2026. **Sonnet does 58 of the 86 work packages. Opus does 28**, and guides and reviews all of Sonnet's.

## Why this split

Most of this plan is well-bounded building work with tests that say when it is right, which suits Sonnet. Opus keeps the work
where a mistake is costly, hard to see in a test, or copied by everything after it:

- **Patterns others copy:** the glass tokens, the sheet, the `Workspace.tsx` split and the shell.
- **Integrity and authority:** the startup contract, checked asset delivery, saved-place access rules.
- **Judgement:** where each interaction goes, search ranking, colours, icons, wording, and whether a screen feels right.
- **Evidence:** which acceptance receipts still stand.

| Phase | Sonnet | Opus |
| --- | --- | --- |
| 1 | P1.1, P1.2, P1.4, P1.5, P1.6 | P1.3, P1.7 |
| 2 | P2.1, P2.3, P2.5, P2.6, P2.7, P2.9 | P2.2, P2.4, P2.8 |
| 3 | P3.2, P3.3, P3.4, P3.6, P3.7, P3.8 | P3.1, P3.5, P3.9 |
| 4 | P4.3, P4.4, P4.5, P4.6, P4.7, P4.8, P4.9, P4.10, P4.11 | P4.1, P4.2, P4.12 |
| 5 | P5.2, P5.3, P5.4, P5.5, P5.8, P5.9, P5.10, P5.11 | P5.1, P5.6, P5.7, P5.12 |
| 6 | P6.1, P6.2, P6.4, P6.5, P6.6, P6.7, P6.8 | P6.3, P6.9 |
| 7 | P7.2, P7.3, P7.5, P7.6, P7.7, P7.8 | P7.1, P7.4, P7.9 |
| 8 | P8.2, P8.3, P8.5, P8.8, P8.9 | P8.1, P8.4, P8.6, P8.7, P8.10 |
| 9 | P9.1, P9.2, P9.4, P9.5, P9.7, P9.8 | P9.3, P9.6, P9.9 |

## How a package runs

Opus is the main session and stays in charge. Each Sonnet package is one subagent call with `model: "sonnet"`.

1. **Check it is ready.** Every package it waits for is ticked, its tests pass on `main`, and no other package is editing the
   same files.
2. **Brief it** with the template below. Opus reads the current source first and fills in real file names and lines. A brief
   that says "see the plan" is not enough.
3. **Sonnet builds and tests.** It leaves its changes uncommitted.
4. **Opus reviews the diff itself,** reruns the package's tests, and plants one defect of its own. Sonnet's report is not proof.
5. **Fix or send back.** One precise correction goes to the same agent. If the second attempt still misses, Opus finishes the
   package and notes why in the phase's `mistakes_and_improvements.md`.
6. **Opus commits** to MapsService `main` with the package ID in the message, ticks the line, and pushes when no ship is in
   flight (CP-111). Changes in FoodDeliveryAppUI and ApiGateway go to `codex/maps-production-integration` with a PR.

Packages run one at a time by default. Two may run together only when neither waits for the other, their files do not overlap,
and neither plants defects or runs CI in a shared checkout (CP-113). Shipping, waiting on CI and reading long logs also go to a
Sonnet agent, through the existing skills.

## Brief template

```text
Package <ID>: <name>. Working folder: <absolute path>. You are building one part of a larger plan.

Goal: <one or two sentences on what the user will be able to do or what becomes true>
Read first: <plan section>, <files with lines>, <pitfall IDs>, <a finished file to copy the pattern from>
Change only: <files>. Create: <files>. Delete: <files>.
Keep exactly: <accessible names, disclosure wording, validators, API fields, privacy rules>
Do not: commit, push, ship, edit tests to make them pass, add compatibility code, touch other files.
Tests first: <test file and the cases, including the hostile ones>
Done when: <exact commands, all passing>, and <planted defect> makes <named check> fail.
Report: files changed, commands with results, first failures, anything that did not match this brief.
Stop and report instead of guessing if: a named file or line is not as described, a required string or test would have to
change, or the work needs a file outside the list.
```

## Stop and hand to Opus

Sonnet stops, and Opus decides, when a package would:

- change an acceptance assertion, a required sentence, an access rule or an API shape the brief did not give;
- weaken a check, raise a budget or skip a test;
- touch the asset integrity path, the private-data clearing rules or a migration outside its brief;
- need the Oracle host while something else is measuring or shipping there.

## Before the first package

- Run `python3 scripts/testing/liquid_glass_plan.py`. It fails if a file this plan names has gone, if a package's order is
  impossible, or if this page's table no longer matches the checklists.
- Check that the P12-T029 and P15-T025 browser runs of the present interface are finished or have been set aside. On
  22 December another session was running them, and phase 4 changes the screens they test.
- Record the ledger count (490 of 507 passed on 22 December) and the commit the work starts from.

## Order

Phases 1 to 4 are a chain, except that phases 2 and 3 can overlap. After phase 4, the backends of 5, 6 and 7 are independent.
The phase 8 palette can start once phase 2 is done. The site works and can ship at the end of every phase.
