# Quality and hardening: whole map, safe page, less code, measured speed

Written 28 December 2026 from an audit of `main` at `2c3823209` and the live site. Phase 1 is live since 28 December and phase 2 since 29 December. Phases 3 and 4 are live except for what waits for the user ([3](Phase3_Security/checklist.md), [4](Phase4_QualityGates/checklist.md)). The tables below are the state before phase 1.

## Are errors suppressed when tiles are made? Yes, in four places

| What was found | How checked | Phase |
| --- | --- | --- |
| The build left out **1,816 shapes** and only wrote them to a file. Nothing failed or warned. Among them are the state boundaries of **Maharashtra, Karnataka, Telangana and Arunachal Pradesh**. The cause is fixed in the source since 3 November (`803e6386b`), but the live tiles are of 28 October and were never rebuilt. | `scripts/national/basemap_audit.py` on the live archive; build receipts | 2 |
| When a stored tile cannot be read, the server answers 503 and **drops the cause without a log**. The gateway's per-client refusal (429) of a tile is not logged either. | `internal/publicmaps/hosting.go` lines 490 and 537; `MapsGatewayFilter.java` line 181 | 1 |
| A tile answer with no bytes is passed on as "nothing here" and **cached for a year**. | `nationalTile` in `hosting.go` | 1 |
| The page **never asks again** for a tile that failed. The hole stays, and one failed tile marks the whole map as "didn't load". | Read in `useMapInstance.ts` line 84 and MapLibre 6.15.0; not yet reproduced | 1 |

Two things look like missing tiles but are not errors: **the sea has the colour of empty land**, because the tiles hold no sea; and large tiles come late.

Not found: a broken tile. 224 live tiles answered without an error, no polygon of 9,076 that cross a tile edge is missing on the other side, and Planetiler reported no data errors. **Which cause you saw is not known**; a place and zoom would tell.

## The other findings

| Area | Finding | Phase |
| --- | --- | --- |
| **Speed** | Tiles carry data that no style draws. The largest is 2.4 MB (zoom 4). With only what is drawn, zoom 3 goes from 2,124 to 77 KB, zoom 2 from 1,746 to 23 KB, zoom 13 from 914 to 211 KB. This is the largest gain found. | 2 |
| | Two open items without a known cause: search answers 504 shortly after some deploys; the first tile on a phone took 3.4 s against a 3.0 s target (one measurement). | 7 |
| | The type-ahead already uses prefix tables, binary search and a bounded edit distance. No change. | — |
| **Security** | The page sends no Content-Security-Policy, HSTS, frame, referrer or permissions header. | 3 |
| | The database container is the only long-running one without dropped capabilities and `no-new-privileges`. | 3 |
| | Vite 8.3.4 has a critical advisory (development server, when open to a network; ours listens on 127.0.0.1). Fixed in 8.4.6. | 3 |
| | No completed vulnerability scan of the live images is known. Nothing scans Go dependencies, code or secrets beyond three signatures. | 3 |
| **SOLID and patterns** | 135 of 2,088 Go functions are over complexity 30, 26 over 60. The worst does everything itself: `PreparePBFStream` 184, `releasestartup.Config.validate` 136, `ProjectPBFStream` 133, `releasestartup.Start` 117, `metadata.EditorHandler` 100, `areas.SavedHandler` 98. | 4, 6 |
| **Duplicate code** | 24 groups of identical Go functions, about 30 private SHA-256 helpers, about 14 strict JSON readers beside the shared one, 5 body readers in the page, 54 extra copies in live Python tools. | 5 |
| **Silent failures** | 10 Go handler files can answer 5xx without a log. | 5 |
| **CI and tests** | No static analysis beyond `go vet` and `tsc`. Nothing stops new duplicates or large functions. Coverage is not guarded (`metadata` 46 %, `releasestartup` 49 %, `savedplaces` 50 %). No fuzz tests. | 4 |
| | Ships take about 6 to 8 minutes, inside the target of the FasterPipeline plan. No change. | — |

## Phases and models

The lowest model that can do the work well. **Opus reviews every phase**: it reads the real diff and runs the validation again. A report by the model that did the work is not proof.

| Phase | Work | Review | Why this model | Needs |
| --- | --- | --- | --- | --- |
| [1 Tiles that recover](Phase1_TilesThatRecover/plan.md) | **Opus** page recovery; **Sonnet** logs and tests | Opus, new context | Retry timing and map state are concurrency; the logs are specified | — |
| [2 Complete, smaller tiles](Phase2_CompleteSmallerTiles/plan.md) | **Opus** map profile and sea; **Sonnet** audit gate; **Haiku** runs the build | Opus, new context | A wrong tile format is dear to undo | Decisions A, B |
| [3 Security](Phase3_Security/plan.md) | **Opus** page policy and database; **Sonnet** the rest | Opus, new context | A wrong policy breaks the page or protects nothing | Decision C for scanners |
| [4 Quality gates](Phase4_QualityGates/plan.md) | **Sonnet** | Opus | Fully specified; the counting tools exist | Decision C for `staticcheck` |
| [5 Shared code](Phase5_SharedCode/plan.md) | **Opus** the shared functions; **Sonnet** replaces the callers | Opus | One design, many mechanical edits | 4 |
| [6 Split the large units](Phase6_SplitLargeUnits/plan.md) | **Sonnet** handlers and page; **Opus** startup and import | Opus, new context for Opus work | Import and startup carry order and failure rules | 4, 5; decision D |
| [7 Measured speed](Phase7_MeasuredSpeed/plan.md) | **Opus** finds causes; **Sonnet** benchmarks and fixes; **Haiku** runs | Opus | Unknown causes first | 2 live |
| [8 Final check and ship](Phase8_FinalCheckAndShip/plan.md) | **Haiku** runs; **Sonnet** records | Opus | Existing scripts do it | All before; decision E |

**Move up:** if Sonnet fails the same validation twice, or needs a decision the plan does not make, Opus takes that item and the checklist says why.

**Order:** 1, 2, 3 and 4 do not depend on each other. Start with 1: it helps with every kind of lost tile. Phases 1 and 3 may ship as soon as they pass.

## Decisions for the user

| | Decision | Advice |
| --- | --- | --- |
| **Now** | **The HTTPS certificates of maps.labouffe.in end on 6 January 2027 and have not renewed.** The daily check has failed since 25 December. Look in Cloudflare under SSL/TLS, Edge Certificates. This does not wait for the plan. | Do it this week |
| A | Rebuild the India tiles once on this Mac (90 GB free). National builds were put off on 19 December. Without it the four state boundaries, the sea and the smaller tiles do not arrive. | Yes |
| B | Download OpenStreetMap's water polygons for the sea. Name, size and hash are shown before the download. | Yes |
| C | Download `govulncheck` and `staticcheck` (`gitleaks` is not needed: the project's own key scan covers it), and scan every week. Ships stay without a scan, as decided on 23 December. | Yes |
| D | Phase 6 changes files that recorded acceptance checks were made with. Phase 4 lists which; choose what to run again. | Choose after phase 4 |
| E | Each ship to the live site. | Asked each time |

## Rules

- Nothing is changed for a score. A function is split when it does several jobs; code is shared when it is the same rule, not when it looks alike.
- No old and new version side by side: every caller changes in the same step.
- Every new guard is seen to fail: `scripts/testing/mutate.py` puts the defect back.
- No end-to-end tests are added. Unit tests, contract tests and validators only; the few main risks, each once.
- Finished one-time recorders under `scripts/testing` are not touched. Their receipts may name their hashes.
- Load and speed runs go to the Oracle server, never this Mac's Docker. No national build runs on that server.

## Tools of this plan

| Command | Says |
| --- | --- |
| `python3 docs/implementation-plan/QualityAndHardening/tools/validate.py 1` | Which checks of phase 1 pass (`--live` adds the live site) |
| `python3 scripts/national/basemap_audit.py ARCHIVE` | Missing states, seams, sea, largest tiles, shapes left out (8 s) |
| `python3 scripts/dev/design_budget.py` | Anything worse than `config/design-budget.json`: complexity, copies, silent Go handlers |
| `python3 scripts/testing/receipts_of.py FILE…` | Which recorded checks name a file, and would be lost by a change |

The audit tools of the first day moved to `scripts/` in phases 2 and 4 and are gates now.
