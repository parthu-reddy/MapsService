# Phase 12 — human responsibility

## H12a — Where to build national address/POI search (Nominatim)

Both earlier national imports stopped on disk quota (19 GB, 32 GB). The Mac has 43 GB free and 16 GB RAM; the VM has
88 GB free and 20 GB free RAM but serves the site, and the adopted same-host build limits are 1 CPU / 4 GiB / 20 GiB
scratch. Options to decide when this step is reached (the agent measures the real requirement first and brings the
numbers): build on the Mac with the archive drive mounted for scratch, build on the VM outside those limits during a
quiet window, or a separate free-tier build host.

**Blocks:** address and POI search only. PIN and settlement search, postal and routing do not wait for it.

### Measured requirement (agent, 3 Dec 2026 — read from the retained run records, no new import)

Source: OSM India `ac4a79b5…6c06`, 1,711,013,503 B (1.71 GB PBF): 261,587,745 nodes, 30,101,478 ways, 206,043
relations. Engine `mediagis/nominatim:5.3` (pinned digest in `config/operator/national-search.local.policy.json`).

| Run (29 Oct) | Limits | Reached | Stopped |
|---|---|---|---|
| `20261029T-first-current_disk19-inactive-attempt` | 19 GiB disk | osm2pgsql import | `JOB_DISK_QUOTA` after 607 s |
| `20261029T-first32-inactive-retry` | 2 CPU, 4 GiB RAM, 32 GiB disk, 256 MiB osm2pgsql cache | import finished (nodes 5 m 45 s, ways 25 m 48 s, relations 2 m 35 s); stopped while clustering table `place` | `JOB_DISK_QUOTA` after 2,256 s; 34,410,454,910 B on disk at retirement (`scratch-retirement.json`) |

Measured: the import alone needs **more than 34.4 GB** before Nominatim's indexing/ranking stage, which has not
run yet. The final size is unmeasured. A budget of **80 GiB scratch** (2.3× the measured floor) is an estimate, not
a measurement. Peak RAM stayed inside 4 GiB (not OOM-killed).

Headroom today: Mac 43 GiB free (16 GiB RAM), so it falls short of 80 GiB without the archive drive. The VM has
~88 GB free on `/opt/maps/data` after the 5.5 GB national push, minus the 8 GiB reserve: ~80 GB, so it only just
fits, beside the live site.

**Decision needed (user only, because it chooses where disk/CPU is spent and whether the live host carries a
multi-hour build):**
1. Build on the Mac with `/Volumes/Parthu` mounted as scratch (no effect on the site; the drive must stay mounted
   for the whole build; only the import's 38 min is measured).
2. Build on the VM in a quiet window with an 80 GiB / 2 CPU / 4 GiB cap (uses nearly all spare disk on the host
   that serves the site).
3. A separate free-tier build host.
4. Defer: search stays PIN and named-settlement only.

**Required output:** the chosen option, recorded in `docs/development/INPUT-DECISIONS.md`.

**Provided (3 Dec 2026):** option 2, build on the Oracle VM ("You can do H12a on oracle server itself"), recorded in
`docs/development/INPUT-DECISIONS.md`.

