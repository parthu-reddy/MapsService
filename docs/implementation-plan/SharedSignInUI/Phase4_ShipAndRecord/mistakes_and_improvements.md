# Phase 4: mistakes and improvements

Recorded 10 December 2026.

## Mistakes

1. **The first post-deploy check was done by hand in the in-app browser.** Repeating it on every deploy would
   redo the same work, and an unattended deploy would skip it. It is now `web_sign_in` in `stack.py`
   `public_verify`, which runs on every deploy and verify. Its first fake had one fault missing two markers, which
   let the "copy" guard pass when removed. The fault was split, and each guard was proved red on its own.
2. **A follow-up was prepared without checking the target repository first.** By the time the user approved the
   UIRedesign gate patch, RandomDocuments had already landed a fuller fix (`5131cdd`). Read the target's current
   `main` before preparing or applying a cross-repository patch.

## Improvements kept

- The re-pin after the merge (`dadcace`) reused the whole verification set as one command sequence. The
  foundation run then proved both previously unverified items: `CHECKOUT_TOKEN` access and the Linux digest.
