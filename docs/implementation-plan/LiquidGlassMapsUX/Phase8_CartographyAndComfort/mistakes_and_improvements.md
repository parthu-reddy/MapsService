# Phase 8: mistakes and improvements

- **A reworded message switched a button off.** The PIN retry button compared the message with its old words, so it could not appear. Compare with
  the entry in `shell/copy.ts`, never with words typed again (CP-143). A test now looks for such comparisons.
- **Two deploy checks could not start.** They load the page's own code, and one new import broke their loader. Nobody noticed, because nothing ran
  them. A unit test now loads both.
- **The contrast check was run on the wrong bundle.** Built without the India source, the bundle has the small test style, and the check reported
  18 faults that the real style does not have. Pass `--osm-india-source-sha256` before believing its result.
- **The Firefox check failed on its own request.** Playwright cannot unpack the compression Firefox asks for. The check now asks for gzip.
- **Moving 330 names was safe because it was compared by a script:** the built screens before and after were the same except for one intended change.
