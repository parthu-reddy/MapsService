# Phase 7: measured speed

Model: Opus finds causes and chooses (7.1, 7.3); Sonnet writes benchmarks and fixes (7.2, 7.4); Haiku runs and waits (7.5)
Review: Opus

## Goal

Faster where a visitor waits, shown by numbers. Smaller tiles (phase 2) are the largest gain, so this phase starts when they are live.

## Questions, in this order

| # | Question | Known | First step |
| --- | --- | --- | --- |
| 1 | Why does search answer 504 shortly after some deploys? | One cause was found and fixed on 24 December (an index file missing from the files read into memory at start). It is not known whether it still happens | Read the logs of the last ships. If it does not happen any more, close this |
| 2 | What fills the first map on a phone? | First tile 3.4 s against 3.0 s, measured once; the first load was 7 s in a slow hidden browser pane | Five cold loads; split into page, code, style, first tile, drawing |
| 3 | Do map requests wait for each other at the start? | Not measured | The same recording: which request starts only after another ends |
| 4 | Where does the Go code spend time and memory under load? | Only one file has benchmarks | Profile of the running service during the existing Oracle load run |

## Rules

- **No change without a number.** Measure, name the cause, change one thing, measure again on the same machine.
- A change stays only if the median of at least five runs gets 10 % better and nothing else gets worse. Otherwise it is taken back, unless it is still faster and the user decides to keep it; `measured.json` then holds that decision (`user_decision`).
- Go benchmarks for the paths that run per request: tile, suggestion, search answer, admission, strict JSON. They are for comparing by hand; CI machines are too uneven for a time limit, so CI guards only **memory allocations per call**.
- Load runs on the Oracle server at a quiet time, with the existing scripts and stop rules.

## Already checked, no change

Type-ahead search (prefix tables, binary search, bounded edit distance); hashing a tile for its ETag (0.11 ms for 350 KB); compressed copies and long caching of page files; stored tiles are passed on without being compressed again; ship time.
