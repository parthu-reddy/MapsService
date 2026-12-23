# Faster pipeline: from commit to live in under 8 minutes

Written 22 December 2026 against `main` at `bd8b3967d`, finished on 23 December 2026; see [measured after](#measured-after). It covers the MapsService pipeline (checks, image
publishing, deploy to `maps.labouffe.in`). The Food Delivery repositories' own pipelines were not measured. Who does what is in
[EXECUTION.md](EXECUTION.md).

## Where the time goes

A ship that works takes about **21 minutes** of machine time. The hours come from what happens around it.

| Part | Measured | How |
| --- | --- | --- |
| Checks (`foundation-checks`) | 10.4 min | run 51019973941 |
| Build and publish images | 4.9 min | run 51022069134 |
| Deploy to the server | 5.7 min (3.8 to 5.7 in the last nine) | deploy receipts, `20261222T093738Z` the latest |
| Oldest unshipped commit to live | median 0.7 h, but **over 3 h in 6 of 24 publishes, up to 50 h** | git history joined to deploy receipts since 11 December. Approximate: "served" is judged by folder |
| Check runs refused for billing | 38 of the last 395 `foundation-checks` runs | failed runs shorter than 30 s; those opened show the billing message |
| Check runs that really failed | 31 of 395 | same list |
| Ships whose wait for checks ended in failure | 14 of 38 recorded in session logs | `ship.py` stage lines |

### What makes each part slow

| # | Cause | Evidence | Phase |
| --- | --- | --- | --- |
| 1 | One test stage, `performance-node`, takes **337 of the 534 s** `ci.py` runs. Its tests run in real time, one after another. The 20 stages also run one after another on one machine. | Stage timestamps of three runs: 336, 336 and 338 s. Next are `performance` 57–72 s and `go-race` 53–62 s | 2 |
| 2 | A failure is reported late. In run 51017506342, stage 4 failed after about 15 s and the run ended 8.5 minutes later. | Stage timestamps | 2, 4 |
| 3 | Every publish rebuilds all the images. Valhalla's, Nominatim's and Planetiler's Dockerfiles last changed on 6 and 12 December, and there have been **46 publishes** since 1 December. | `git log` per input; the build jobs have no condition | 3 |
| 4 | The gateway is recompiled and retested (99 s) for a Java commit that was already built. | `gateway` job; the pin last changed on 19 December | 3 |
| 5 | `ship.py` waits for the whole publish run, including 97 s of deleting old images that the deploy does not need. | Job times; `wait()` in `scripts/deploy/ship.py` | 4 |
| 6 | Checks and builds run one after the other, though neither needs the other's output. Only the pin does. | `gate` job in the workflow | 4 |
| 7 | Every deploy that changes anything recreates **all 13 containers**, database and search included. Rebuilt images change every digest, and one global fingerprint forces the rest. | `recreated` in every publishing receipt; `GENERATION` in `scripts/deploy/stack.py` | 3, 5 |
| 8 | Secrets are fetched twice per deploy (76 s and 38 s in the ship examined). Each pass also hashes every small file on the server's disk. | `maintain_secrets` is called in `run_deploy` and again in `up` | 5 |
| 9 | 80 to 145 s of a deploy is unexplained: the web build and the public checks on the Mac are not timed. | Receipt length minus the 195 s of timed remote stages | 1, 5 |
| 10 | Cheap failures are found on GitHub. Of 13 real check failures with a named stage, **11 were in stages that take under 30 s** (repository guard 3, foundation 4, deploy 4). | Failed-run logs | 6 |
| 11 | Planted-defect runs took about 4.6 hours of local waiting in the recent session logs. They are locked to one at a time per checkout. | Session command timings; `exclusive()` in `scripts/testing/mutate.py` | 6 |

**Also found, and not about speed:** the vulnerability scan has not run since 19 December. Every scan started after a ship since then was
refused, because `ship_public.py` makes the repository private just before the scan is dispatched. The last two scans that did run failed on
known vulnerabilities. The part of the list read for this plan names the `cache` image, which only the local stack uses; the rest was not read. Phase 4 fixes the refusal. The findings need a fresh scan.

## Targets

These are estimates until phase 7 proves them on real ships.

| Kind of change | Now | Target | Why it should be reachable |
| --- | --- | --- | --- |
| Application code | 21 min | **8 min or less** | checks and builds side by side (5 min), deploy of changed services (2.5 min) |
| Configuration only (`--skip-publish`) | 14 to 16 min | 6 min or less | parallel checks, then the short deploy |
| Documents, tests or records only | often shipped with the rest | no deploy | the ship says nothing served has changed |
| A failure in a cheap check | up to 10 min | under 1 min | found before GitHub is involved |
| Repository public | about 16 min | about 5 min | one run instead of two |

### Measured after

The two ordinary ships after the work, one after the other, on 23 December 2026. Before: the ship of 22 December, when the checks ran on their own before it.

| | Before | `ba347ff28` | `d03315f5f` | Budget |
| --- | --- | --- | --- | --- |
| Checks on GitHub | 663 s | 224 s | 186 s | 240 s |
| Start to image pins | 304 s, after the checks | 237 s, checks included | 198 s, checks included | 300 s |
| Deploy | 368 s | 111 s | 55 s | 150 s |
| Containers restarted | 13 | 7 | 0 | |
| `ship.py`, everything | 1,375 s | 467 s | 365 s | 480 s |

- **Met:** application code in 8 minutes or less, on both.
- **Missed:** a failure in a cheap check in under 1 minute. The local check before a ship takes 93 to 101 s here, and 107.5 s in the median of phase 6.
- **Not measured on a real ship:** configuration only, and documents only. The public time no longer applies, because the repository stays public.

No test, scan, pin, provenance check or post-deploy check is removed. The savings come from running things side by side, not repeating
unchanged work, and finding failures earlier.

## Phases

| Phase | Owns | Depends on |
| --- | --- | --- |
| [1 Measure](Phase1_Measure/plan.md) | One report of every ship's stages; the unexplained deploy time; which receipts pin the files we change | — |
| [2 Fast checks](Phase2_FastChecks/plan.md) | Checks split into parallel jobs, the slow suite sharded | 1 |
| [3 Build only what changed](Phase3_BuildOnlyWhatChanged/plan.md) | An input fingerprint per image; unchanged images keep their pin | 1 |
| [4 One run](Phase4_OneRun/plan.md) | Checks and builds in one workflow run; the deploy starts when pins land; the scan runs again | 2, 3 |
| [5 Deploy only what changed](Phase5_DeployOnlyWhatChanged/plan.md) | Restart only affected services; one secrets pass; faster checks | 1 (full benefit after 3) |
| [6 Fewer failed ships](Phase6_FewerFailedShips/plan.md) | A one-minute check before every ship; "nothing to ship"; parallel planted defects | 1; its ship plan needs 3 and 5 |
| [7 Prove and hand over](Phase7_ProveAndHandOver/plan.md) | Five real ships inside the targets; skills and guides updated | 2 to 6 |

Phases 2, 3 and 5 touch different files and are independent. **If only one thing is done first, do phase 2:** it takes the most time off
every ship and does not touch the server.

## Decisions taken

1. **Tests are not skipped by guessing what a change affects.** Parallel jobs already bring checks to about 3 minutes, and a wrong guess
   would ship an untested change.
2. **Real-time tests stay in real time, one at a time per machine.** They measure generator timing, so running several on one machine
   could make them fail for the wrong reason. They are spread over separate machines instead.
3. **No self-hosted runner.** The serving server must not carry builds, and a Mac is not Linux. The 22 December failure was exactly a
   macOS and Linux difference.
4. **Edit in place, no old path kept.** Each phase replaces the old workflow or function in the same change (global rule 7).
5. **Measurements ride on ordinary ships.** Nothing is deployed just to time it, and never while a staging measurement runs.

## Decisions for the user

| ID | Question | Recommendation | Blocks |
| --- | --- | --- | --- |
| D1 | GitHub refuses private runs for billing. Fix the payment, or keep opening the repository for each ship? | Fix the payment. The public window shows the whole source and history each time. The plan works either way and cuts the window to about 5 minutes. | Nothing |
| D2 | Unchanged third-party images would no longer pick up system security updates at every publish. How often should they be rebuilt? | Every 7 days, and at once when the scan names one. | P3.5 |

## Changes agreed while building (22 December 2026)

- **The vulnerability scan is on hold** (user). Phase 4 leaves the scan as it is today: no scan work, no fresh scan, and the scan checks of phases 4
  and 7 wait until the user takes it up again. Nothing is removed from it.
- **Optimise as far as possible** (user), not only to the targets. Added: the web build runs on the Mac while GitHub checks and builds (P4.4); the Go
  image job reuses its compile cache (P3.5); the server receives only the files that changed, so unchanged folders keep their inode (P5.5).

## Validation

`python3 scripts/testing/pipeline_plan.py` checks this plan's packages, order, counts and file names, and `--next` lists what can start.
**Only the few main things are tested** (user, 23 December): the rule is in [EXECUTION.md](EXECUTION.md#testing-only-the-few-main-things). Phases 1 to 5 are finished
and are not checked again. The checks are in `scripts/testing/pipeline_checks.py`, built by P1.4. A new check counts only after it has
been seen failing on a planted defect.
