# Maps browser E2E

Run the separate TypeScript check before browser fixtures:

```sh
npm --prefix tests/e2e run typecheck
```

The E2E project pins TypeScript, Node.js declarations and PNG declarations in its
own lockfile. Its `tsconfig.json` covers browser tests/configuration and their
imported helpers, with no output and dependency declaration checking enabled.
`npm test` and `npm run list` run this check automatically. Direct fixture runners
that call the Playwright CLI should run this check once before their browser
selection. Playwright transpilation executes TypeScript without checking types;
a browser pass and a compiler pass are separate results.


Run from the workspace root:

```sh
python3 scripts/e2e/run.py
```

The runner uses the exact package lock and project-local browser/npm caches,
checks the current preview build hashes, starts uniquely owned loopback servers
and a capped native tile/font fixture, then removes only its own resources.
It does not connect to the user's in-app browser, use existing cookies, replace
uploads, build national maps, or reset application data. Browser profiles are
temporary. On macOS, the host command sandbox may prevent Chromium IPC; use the
normal approved command escalation rather than disabling Chromium's sandbox.

The default matrix is desktop Chromium/Firefox/WebKit plus Android Chromium and
iPhone WebKit **emulation**. Emulation is not physical mobile acceptance. The
pointer-drag test is a desktop cell; mobile projects exercise touch-tap drawing
and labelled vertex alternatives. Chromium uses the bundled full-browser new headless mode and explicit software
ANGLE/SwiftShader on this Mac, with its browser sandbox enabled. This is no GPU
or production-performance measurement. All browsers/revisions are recorded from
the locked Playwright distribution. First acceptance attempts have zero automatic
retries and stop after the first failure to avoid repeating a shared blocker.
The 60-cell inventory has a 15-minute total bound and a 35-second per-test bound;
no test is retried automatically.

Focused execution examples:

```sh
python3 scripts/e2e/run.py --project chromium-desktop
python3 scripts/e2e/run.py --suite editor --project chromium-desktop --grep 'targeted new hole'
python3 scripts/e2e/run.py --suite map --project webkit-desktop
```

These are selective runs. They do not replace a clean full-current-inventory
result. Run affected tests after a fix, then required regressions; do not repeat
the same manual browser sequence. A suite stopped after failure remains partial.
An empty selection, failed install or absent result cannot become a green run.

Each run gets an immutable `evidence/P02/e2e/<UTC-run>/` directory with commands,
input/build/browser identifiers, original results, HTML/JUnit reports, network
and console records, final screenshots and retained failure trace/video. A run
rejects changed source inputs. The original failing attempts remain intact.

The current editor cases cover exact hole/revision reload, selected-component
vertex changes, explicit hole/part creation/removal, stable IDs, document undo
and redo, unfinished drawing across style changes, cancellation, stale/invalid
atomic rejection, native drag, keyboard alternatives, invalid form values,
triangle minimums, narrow layout and touch-sized controls. The two map cases render native self-authored fixture tiles and the tiny actual
Bengaluru OSM archive, with local fonts and undeclared external origins denied.
The declared viewport fit and independent Mercator calculations select mouse
positions; tests do not inject a map instance or application geometry. For small phone shapes, tests use the visible Zoom in control, wait for the
public zoom output and independently scale the Mercator oracle. The native
first/previous-vertex closing targets remain unchanged. Drawn pointer
coordinates have a declared one-pixel oracle budget; serialized reloads,
untouched geometry, metadata and identities must remain exact.

The suites prove the current local engineering previews only. Physical devices,
production application persistence/RBAC, source rights and real India coverage
remain their separate owning gates. See
[the automation rule](../../docs/testing/AUTOMATION.md) and OG03's phase records.


A narrowly scoped historical reconciliation command exists in
`scripts/e2e/reconcile.py`. It is permitted only when application/runtime inputs
and every other test body are byte identical and only the `newHole` literal and
its test changed. Historical recovered bytes must match the original run hashes.
Fresh five-project hole results and every missing cell are required. It rejects
broader source/helper changes and produces a **combined evidence** index, never
a fresh full-suite result. Original failed/partial runs and their raw results
remain immutable. Use ordinary affected regressions/full runs for other changes.
Current accepted combined evidence is
`evidence/P02/e2e/20261019T134836.064497Z-combined/report.json`.

P09-W05 directions use `python3 scripts/directions/probe.py` for all five pinned
projects at root and `/maps-service/`; use `--project chromium-desktop` for
selective development. The tests run the built workspace against owned native
routing/coverage candidates, with rendered stops/choices/instructions, stale
success/failure barriers, cancellation and style recovery. See
[scope, contracts and complete regression runner](../../docs/development/DIRECTIONS.md).
