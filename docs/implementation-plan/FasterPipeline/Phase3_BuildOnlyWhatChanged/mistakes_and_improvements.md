# Phase 3: mistakes and improvements

One part of the phase is still open: the ship of a web-only change (P3.7). Its result belongs in the table below.

## Result

| | Before (`cc3bb479e`) | Go change (`8080496b7`, run 51213855266) | Web-only change |
| --- | --- | --- | --- |
| Images built | 14 | 3: `tools`, `public`, `release` | not shipped yet |
| Pins changed | 14 | the same 3 | not shipped yet |
| Publish | 300 s | 199 s, of which 94 s is `cleanup` | not shipped yet |

## Mistakes

- **What joins the jobs was not tested.** Every script had a test and 40 planted defects were caught, but six defects between the jobs survived: artifact names, one `needs`, the
  tags pushed, and the images asked for by hand. Five sat in the `join`, `gateway` and `mirror` jobs, which have not run on GitHub, so a real run would have been the first to notice (CP-136).
- **The brief named the wrong start time.** It asked for pins commits since `run_started_at`, which is the start of the latest attempt. After a second attempt of `cleanup` alone the
  check would have refused a good run. It now uses `created_at`.
- **A planted defect that survives costs a whole test run.** The reviewer's first set ran five test modules for each defect and took over ten minutes. Name the one test expected to
  catch it.

## Improvements for later phases

- `runs()` in `pipeline_checks.py` answers whether GitHub would run a job for given results. Phase 4 changes the jobs and their conditions and can use it. It refuses any
  expression it does not know, so extend it there.
- `phase3` judges any publish run: `python3 scripts/testing/pipeline_checks.py phase3 --run <ID>`. Fetch `main` first, because it reads the pins commit from the local repository.
- A changed fingerprint rule makes `fingerprints_current` refuse every pin until its image is built again. That is right, but expect it.
- The first real run of `gateway`, `mirror`, `join` and the 7-day refresh is still to come. The oldest pins were built on 22 December at 23:40 UTC, so the first publish after
  29 December 23:40 UTC rebuilds eight images, including `gateway` and Valhalla. Look at that run.
