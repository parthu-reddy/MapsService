# Phase 5 checklist

Pitfalls: CP-012, CP-039, CP-046, CP-054, CP-095, CP-124, CP-126. P11-T008 and P11-T009 (multilingual search) are still open:
read their procedures so the index does not contradict them.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P5.1 · Opus** (ready): Fix the index format, normalisation and ranking as failing Go tests with golden
      cases (Latin, Kannada, Hindi, PIN, coordinates, limits, changed-file refusal). Write the query corpus
      `tests/fixtures/suggest/queries.json`.
      Done 23 December 2026, started before P4.12 with the user's go-ahead because it
      touches no page; P5.3 now carries that dependency. 32 queries over 509 real Bengaluru rows; their
      importance is Nominatim's default formula, not measured. The corpus threshold comes from P5.2's build.
- [x] **P5.2 · Sonnet** (after P5.1): Implement the index package and `cmd/maps-suggest-build`. Reuse the read-only
      database checks in `internal/countrysearch`. Build Bengaluru and record time, memory and size.
      State on 23 December 2026: the code is done and reviewed. The Go tests pass with `-race`, and ten planted defects each
      failed a named test. The SQL and the command ran against a restored 15-row Nominatim 5.3.2 test database.
      **Bengaluru build, 23 December 2026, on the Mac by the user's choice** (container capped at 2 CPUs and 2 GiB, other work
      running): 35,157 rows read, 315 without a searchable name, 28,459 indexed; 1.16 s, 47 MB peak memory, 4.4 MB index;
      8.7 s with the database restore. A second build gave the same index SHA-256 (`88ba65aa…49f7`). The corpus passed 32 of
      32, so its threshold is 1.0; it fails when importance is ignored. The slowest query took 0.2 ms. No prefix passed the
      32,768 limit, so the precomputed tables are proven by tests only, and these numbers do not predict India's.
      Commands, from the repository root: `CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -o <binary>
      ./cmd/maps-suggest-build`, `scripts/national/suggest_region.sh .tools/regional/bengaluru/v1 <binary> <Nominatim image>
      <new output folder>`, then `SUGGEST_INDEX=<output>/index go test -v -run TestCorpusOnBuiltIndex ./internal/suggest`.
- [x] **P5.3 · Sonnet** (after P4.12, P5.2): Serve `suggest` with the absent-index behaviour, update the contract, the release
      adapter's allow-list and the logs (never the query text). Add the benchmark.
      Built 23 December 2026 in `internal/nationalrelease/suggest.go`. The index is optional (`suggest` in the set's configuration) and has its
      own 16-request gate. `suggest.available` is a field of its own in the startup document, because `features` must match `/api/v1/capabilities`.
      A configured index changes the set's identity. One request took 35 µs over the 509 fixture rows. **Not tested:** `Start` with a real index
      (needs the routing engine). **For P5.7:** `stack.py configure`, the mount and the memory limit do not know the index yet.
- [x] **P5.4 · Sonnet** (after P5.3): Gateway policies for both `suggest` paths on `codex/maps-production-integration`,
      with tests.
      Built 23 December 2026: ApiGateway `a617ad4`, merged in pull request 13. It admits the release-set path alone: no service with an index answers
      `/api/v1/suggest` directly, and the gateway admits only paths that a service serves.
- [x] **P5.5 · Sonnet** (after P4.12): Place details with `extratags=1` and the allow-list, with a test for every field
      and every rejection, on server and client.
      Built 23 December 2026. Lookup alone asks for the tags. A value that fails its rule is dropped, never logged. Not
      checked: that the deployed India database holds these tags (the build script imports the `full` style).
- [x] **P5.6 · Opus** (after P5.3, P5.4, P5.5): Review the backend: privacy, limits, pinned files, ranking on the
      corpus. Open the gateway PR.
      Reviewed 23 December 2026. Neither the service, the gateway nor the web proxy logs what was typed. Type-ahead has its own
      16 slots. The index files are pinned by hash and checked again at every request. Ranking passed 32 of 32 on the
      Bengaluru index (P5.2). The gateway text is in `docs/integration/JAVA-CHANGE-REQUIREMENTS.md`; pushing it to PR 13 waits for the user.
- [x] **P5.7 · Opus** (after P5.6): Build the India index, connect it to search, and ship it.
      Built, connected and shipped 23 December 2026. The user gave the Overture places file and asked to merge it into search. The build runs on the
      Mac without a search database, from the OSM India extract and that file, so U3 no longer needs a build machine.
      **India build:** 5,055,073 places, 3,618,957 of them from Overture; 164 s, 5.0 GB peak memory, 1,205,968,157 bytes. The 32 examples pass, slowest 5.7 ms; the slowest
      spot check was "hdfc bank" at 23 ms. Reading the extract took 272 s. From Overture 3,799,386 of 4,973,908 rows are used; left out are 1,163,202 with a confidence below
      0.4, 11,218 with unusable names and 102 closed places.
      Commands: `scripts/national/suggest_osm.py`, `scripts/national/suggest_overture.py`, then `cmd/maps-suggest-build --osm --overture --output`. The result is pinned in
      `config/deploy/national-services.json`.
      **Ship:** ApiGateway `bae227a` (PR 14) merged, the index uploaded and verified (1.2 GB, 219 s with the checks), then `298dc7a98` shipped in 460 s: publish 202 s, deploy 127 s,
      inside every budget. The release service peaked at 510 MiB of its 2 GB.
      **Live checks:** all 19 of `national_services_check.py` and every visit of `staging_main_checks.mjs`, one of which opens an Overture place. First run: one settlement search
      timed out (504) minutes after the deploy, which also failed the header check; the second run was clean. The route visits failed because "Chinnaswamy" now suggests
      the stadium first, whose centre is more than 50 m from a road; they pass with a street as the first stop. Pictures: `evidence/ux-live-checks-20261223-3`.
      **Known limits:** a name together with a locality ("truffles koramangala") finds nothing while typing; nearby places use OpenStreetMap only; some Overture places are wrong or repeated.
- [x] **P5.8 · Sonnet** (after P5.6): Omnibox logic, tests first: debounce, one request in flight, coordinates in either
      order, recent searches (20, clearable, never sent), hidden type-ahead when unavailable.
- [x] **P5.9 · Sonnet** (after P5.8): Results level and the full place card. Delete `SearchPanel.tsx` once its behaviour
      has moved.
- [x] **P5.10 · Sonnet** (after P5.9): PIN level. Delete `PostalExplorer.tsx` and `PostalPointLookup.tsx`. Keep the
      required ambiguity and directory-only wording.
- [x] **P5.11 · Sonnet** (after P5.10): Update the search and PIN specs for the main checks in `validation.md`, run them once and take the pictures. List the rest as not tested.
- [x] **P5.12 · Opus** (after P5.11): Review diff and pictures, commit, ship through a Sonnet agent, one staging check. `PROGRESS.md` and lessons.
      Shipped 23 December 2026 at `ba347ff28`, after the gateway on its own at `98cabc14b`. The live main checks passed 20 of 20, once:
      search, place card and PIN. P5.12 no longer waits for P5.7: that line itself says to go on
      without an answer to U3. P5.7 stays open, so type-ahead is off on the live site.

## P5.11 record, 23 December 2026: main checks

Run with `scripts/testing/staging_main_checks.mjs OUT_DIR --preview`: the built page, with the live site's own map, search and PIN answers.

- **Pass:** a suggestion opens its place card (Chromium light and dark, iPhone); the same with type-ahead off, where Enter searches, and nothing
  asked for a suggestion; PIN 560001 opens with its boundary and neighbours (Chromium). No page errors.
- **Suggestions came from a stand-in** built on the live search. The real `suggest` service was not tried in a browser.
- **Found by looking, and fixed:** the card's buttons lay below a list of raw address fields. It now shows name, category, address, then the
  buttons, as the plan says; the fields are under "About this data".
- The older browser specs still name controls that are gone; they were not updated and not run, and are listed in `HANDOVER.md`.
