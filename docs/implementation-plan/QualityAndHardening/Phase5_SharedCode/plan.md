# Phase 5: one place for each rule

Model: Opus designs each shared function and its tests (5.1); Sonnet replaces the callers, one row at a time (5.2 to 5.8)
Review: Opus

## Goal

A rule that must be the same everywhere exists once. Every caller changes in the same step, and the old copies are deleted.

| # | Shared unit | Replaces | Watch for |
| --- | --- | --- | --- |
| 1 | `internal/platform/digest`: hex SHA-256 of bytes, text, reader | About 30 private helpers | A test that calculates a hash itself to check the code keeps its own |
| 2 | `httpapi.StrictObject`, with a size limit | About 14 strict JSON readers | They may differ: unknown fields, repeated keys, trailing data, numbers. **Write each one's rules in a table first.** A real difference stays, with its reason |
| 3 | One error answer in `httpapi` that always records the cause of a 5xx | 10 `fail` helpers without a log. Read one by one: **6 were silent**; three log just before they answer, and one only refuses | Done with `httpapi.ServerFault` and one table of log names in place of 70 branches. Public answers stay byte for byte the same |
| 4 | `internal/platform/geodesy`: distance, earth radius 6371008.8 | Go copies of the distance formula | SQL and Valhalla have their own; not touched |
| 5 | `internal/platform/command`: signal, exit code, error line | 8 identical `main` | Exit codes are read by operator scripts |
| 6 | One load gate | `internal/publicmaps/admission.go` and `proxy/admission/admission.go` | Two Go modules, and the proxy image copies only `proxy/`. Compare behaviour first. **Share it only if the rules are equal and no image gets a larger build input**; else keep both and write why |
| 7 | `apps/web/src/net/read-bounded.ts`: read an answer up to a limit | 5 hand-written readers; earth radius in `navigate/progress.ts` | Cancelling, and what a cut-off answer does |
| 8 | `scripts/lib/files.py`: file hash, time stamp, safe write | 54 copies in live tools | A finished one-time recorder whose hash a receipt names is not live |
| — | Remaining groups of the 24 | `begin`, `validEscapes` and others | Same rule: share in the package that owns it. Only alike by chance: note in the budget |

## How

- **No new outside library** is needed: Go's and Python's standard libraries and the packages above cover all rows.
- A shared package may import only the standard library, so it never pulls one domain into another.
- Order: 1, 3, 2, then the rest. Row 3 closes the silent failures and is worth most.
- Per row: characterisation tests on the present behaviour, the shared unit, all callers, delete the copies, lower the budget. A row is finished before the next starts.

## Row 2: the rules of the strict readers, read one by one on 29 December 2026

There were 41 readers, not 14, and 13 of them carried their own walker against keys that come twice. The walkers differed in length, depth and `null` only.
`internal/platform/strictjson` has those three as settings. Each package keeps its own error.

| Reader | Longest | Depth | Changed |
| --- | --- | --- | --- |
| `nationaltiles`, `terrain` | 64 KiB | 8, 4 | Nothing; both refuse `null` |
| `releases`, `catalogue`, `buildplan`, `releasestartup` | As before | 8, 8, 8, 6 | Nothing |
| `searchindex`, `routinggraph` | As before | 16, 32 | Text that is not UTF-8 is refused |
| `enginejobs`, `osmstaging` | 64 KiB | 32, 1 | The same; `enginejobs` had no depth limit |
| `publicmaps`, `mapassets`, `regionalmap`, `securityrecovery`, `identity`, `suggest`, `nationalrelease` (search), `database` (schema window) | As before | 32 or 8 | **A key that comes twice is refused; it was accepted, and the last one won.** Text that is not UTF-8 and deeper nesting are refused as well |

Kept, with the reason:

| Reader | Why |
| --- | --- |
| `httpapi` (4) | Tells the caller about unsafe numbers with its own code |
| `ingestion` (6), `postalgeometry` | Own codes per fault, refuses `$ref` and `href`, 64 levels |
| `relations` | Reads a visitor's request and accepts a key that comes twice; refusing it would change a public answer |
| `postalgraph` | Asks for exactly five fields |
| `areas`, `roads`, `routing`, `routingcontrols`, `savedroutes`, `edge` | Decode a part of a document whose rules were checked before |
| `nationalrelease` (postal), `quality`, `securityjournal` | Up to 32 MB with a fixed hash, or signed by this program: a second pass gains nothing |

## Row 6: both load gates stay

`internal/publicmaps/admission.go` and `proxy/admission/admission.go` count and wait alike, but sharing them fails the rule above. They are in two Go modules, and
`deploy/Dockerfile.proxy` copies only `proxy/`: a shared package would send the main module into the proxy's build and rebuild the proxy on every change there.
Their edges differ as well: one refuses with the gateway's request ID and logs with `slog`; the other makes its own ID, logs with Caddy's logger and has a class.
About 40 lines are alike.

## Row 8 and the rest: copies that stay

54 extra copies in the Python tools became 11, and 24 identical groups in Go became 5.

| Copy | Why it stays |
| --- | --- |
| Go: `latencies.add`, `latencies.take`, `raise` | The two gates above |
| Go: `limits` of two policies, `Load` of three small configurations | Each belongs to its own type; sharing needs more code than it saves |
| Python: `run`, `write`, `at_1x`, `__init__` in `scripts/performance` (5) | These files run alone on the test server or with `python3 -I`, so they import nothing |
| Python: `staging.py` and `benchmark_evidence.py` file hash; `facts_from` in `host_setup.py` | A passed check (P11-T017, P14-T023, P15-T008) names the file's hash; a change would put the check out of date |
| Python: `call` and `start` of two browser runners, `metres`, `main` of two plan checkers, `path` | One use each, tied to the variables around it |

## Small differences, on purpose

- `maps-postal-graph` no longer names TLS 1.2 as its lowest version; Go's client has that as its default.
- The distance in search suggestions uses 6371.0088 km in place of 6371.0 km: 1.4 parts in a million.
- An empty or too long answer has the same two texts everywhere on the page.
