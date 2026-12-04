# Phase 12 mistakes and improvements

Recorded after the phase completed on 4 December 2026. Covers national postal, place and routing (3 Dec) and national
address/POI search (H12a, 4 Dec), all from observed events.

## Routing (3 December)

- The live check was 13/13 green while the browser refused every route. The coverage release id was not UUIDv4, and an
  off-road stop showed as an outage. The check now runs the browser's own validator on live answers
  (`browser_accepts_route`) and includes an off-road stop. Both checks were seen red first. CP-095.

## National search build and probe (4 December)

- A probe run through one ssh session lost its whole result when the connection ended (exit 255 after 588 s) while
  the VM kept working. Six POI sample queries were each a sequential scan of 10.7M rows (76 s). Probes now run
  detached and are polled. The sample filters on a box over the indexed geometry first (0.17 s), proved to return
  the same rows as the full scan in all six cases. CP-097.
- I nearly reported that "Nominatim misses the nearest café" from answers centred on two different points. Against
  the same centre, all six cases passed the live rule. Compare the engine with the oracle for the same request.
  CP-097.
- `memory.peak` read the 4 GiB cap during the import because it counts page cache. Anonymous memory (about 1 GB) is
  now sampled from `memory.stat` into `memory.tsv`.
- Indexing was CPU-bound at the 2-CPU cap. The user raised the build to 4 CPUs. A clean stop (Postgres checkpoint)
  and `--continue indexing` tripled the rate with no lost work. Disk and memory were not the limit (measured), so
  memory was left at 4 GiB.
- The settlement-name sample assumed the old index, where a name shared by up to 50 records still fits a
  50-result page. Nominatim also matches streets and other features, so "Pardi" lost its hamlet. The sample now uses
  names no other settlement shares (30/30 by node id).
- Two survivors in the first geocoder mutation run (the radius and category filters) showed the tests could not see
  those filters. Added a smaller-radius case and a mixed-category answer. A float64 id printed in exponent form hid
  the second until the decoder used `UseNumber`.

## Deploy (4 December)

- The second secrets fetch of a deploy failed twice as a bare `remote_failed`, and passed every time it ran alone. An
  ERR trap that names the line and exit code found it on the next run: the CA-key scan's `find` exits 1 when a file
  vanishes mid-scan, and `pipefail` failed the step although the count was still exact. `find`'s exit status no longer
  decides the result, and its error paths go to `ca-scan-errors.log`. A fake-`find` test reproduces the failure on the
  old line.
- One later run failed in `vault_secrets.sh` (`vault_fetch_rc_1`). Its stderr is not kept, so the cause is unknown;
  the retry passed.
- The browser intro said addresses and POIs were "not available yet" after they shipped, because the sentence was
  hard-coded. Only the browser pass caught it. It is corrected in `12206b501`.

Verification: deploy `20261204T071951Z` 76/76, national check `20261204T072640Z` 17/17. Browser on 4 Dec: MG Road,
Bengaluru results and a chosen detail; 10 cafés near 77.5946, 12.9716 from release `9cef3635…`.
