# Phase 7: mistakes and improvements

- **The plan asked for five ships and then for two.** Waiting for ships that nobody needed would have kept the plan open for days. Two show that it works, not how steady it is; the
  budget warnings of `ship.py` watch that from now on.
- **One of the two ships changed no image.** `d03315f5f` restarted no container, so its 55 s show the shortest deploy, not a typical one. `ba347ff28`, which restarted 7, is the fairer example.
- **The local check before a ship is now the largest avoidable part:** 93 to 101 s of a ship. It is the one target of phase 6 that was missed.
