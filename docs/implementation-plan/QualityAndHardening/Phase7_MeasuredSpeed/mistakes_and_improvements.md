# Phase 7: mistakes and improvements

| What happened | What to do next time |
| --- | --- |
| The first load run came after phases 1 to 5 were live, so there is no load number from before the plan. | Measure the baseline before the first phase, also for a plan that starts with something else. |
| The change was expected to give 10 % and gave 6 to 10 % on the shipped page. | Measure on the page as shipped before naming a gain; the user decided to keep it. |
| Cold loads of one page took 1.6 or 7 seconds with nothing changed: some went to a far Cloudflare location. | Note the location of every load, and compare only loads of the same one. |
| The profile named no Go function worth a change. | Stop there. Five benchmarks with memory limits guard what is fast already. |
| Shares of processor time from `perf` and from the containers differ, and the first record mixed them. | Name the source beside each share. |
