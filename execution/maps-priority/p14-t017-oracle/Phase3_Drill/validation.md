# Phase 3 validation — gates of the cache drill (fixed before any run, CP-117)

`record.py` judges each gate from the run's raw files: each shard's load result (burst rows, ACL probes, read-back),
the response rows, the cache drill's lines and the controller's report. The report records this file's SHA-256; any
change after the run makes the run unrecordable. Every number below is restated in `record.py`.

**Recordable at all:** procedure P14-T017, stage `drill`, `seconds == 1500`, validation SHA-256 unchanged, controller
`errors == []`, every controller assertion true, drill instants exactly 330,000, 730,000 and 1,130,000 ms. A bounded
run is never the drill of record (`--scaled` only judges it, and writes nothing).

**Definitions.** Times are ms after the shared start. Explicit shed: status 429 or 503 with a refusal code. Impact
window: from the cache drop, 15 s before each burst, to 120 s after the burst. Steady windows: the reference (30 s to the
first drop) and each drill's +120 s to the next drop (or the end). Page cache: `Cached` − `Shmem`. Populations: tiles (`map`) and dynamic (everything else). Latency: offered latency, p95 by
nearest rank, judged with ≥ 20 samples, against workloads.v1.json (map → dynamic_public_mvt, postal_neighbours,
area/note → area_metadata, route_short/long, search_text/poi → forward_geocode, search_reverse → reverse_geocode).

1. **g1_cache_dropped_before_every_burst** — one drop per drill without error, started ≤ 1,000 ms after its plan, done
   before its burst instant, and the page cache after it ≤ 0.5 × before.
2. **g2_stampede_exceeded_admission_and_was_shed** — every drill has exactly 6 × 80 first attempts (20 per hot public key
   per shard: map, postal, search, route; none private, K10), no attempt beyond 3 retries, and at least one explicit shed.
3. **g3_burst_answers_correct_or_explicitly_shed** — every burst attempt is a correct 200 or an explicit shed; no
   attempt was re-sent after anything but a 429/503.
4. **g4_databases_never_collapsed** — per drill ≥ 120 readings, none with an error, both databases read in each, peak
   client connections < max_connections − 3; neither `database` nor `nominatim` restarted.
5. **g5_impact_windows_correct_and_explicit** — in each impact window: no incorrect 2xx, unexplained < 0.005 for tiles
   and for dynamic.
6. **g6_reference_and_recovery_within_budgets** — in every steady window: no incorrect 2xx, < 0.005 of rated
   offers without a 200 for tiles and for dynamic (a named refusal counts: the cache loss is over, so the rated load must
   be served), and every judged endpoint's p95 within its target.
7. **g7_no_private_public_mixing** — no ACL probe answered 2xx; in the 120 s after each burst ≥ half its probes got their
   expected answer (foreign → 404 NOT_FOUND, anonymous → 401); no public 200 set a cookie or said `private`; Cloudflare check: anonymous private read 401, not a cache HIT, hot
   tile matches its capture.
8. **g8_no_acknowledged_write_lost** — six read-back blocks, each complete, 0 lost, with rows.
9. **g9_safety_release_and_cleanup** — the guard never tripped; release and serving containers identical before and
   after; cleanup left 0 of everything.

Verdict: `passed` when all nine hold, else `failed`, recorded either way.
