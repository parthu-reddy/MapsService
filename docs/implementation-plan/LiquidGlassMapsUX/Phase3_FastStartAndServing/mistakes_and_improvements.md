# Phase 3: mistakes and improvements

23 December 2026.

## Mistakes

1. **A limit was set on a number that a change could empty.** The initial JavaScript fell to 84 KiB because the map chunk moved out of it, not because less
   was loaded. A second limit now counts everything the page asks for at once.
2. **Two measurements judged the recorder and not the site.** Desktop Chromium drew on the processor, and WebKit's throwaway profile had no cache. Compare
   the recorder with an ordinary browser before trusting a miss.
3. **The first runs did not record the state of the connection.** A slow link looked the same as a slow page. The last pair could be told apart only because
   the same tiles were timed before and after.
4. **The page waited 0.35 s for nothing on every load.** React holds back content for 300 ms after showing a Suspense fallback. No size or request count
   shows this; only a timeline with an empty gap does.
5. **An ETag that could never match.** The context's expiry changed on every request, so no 304 was possible until a test asked twice.
6. **Five browser suites were already failing before the phase began.** Run the affected suites on the old commit first, or old failures look new.

## What worked

- Replacing only the web files on the live site for a few visits showed the effect of a fix before a ship.
- Keeping the limits and the failed runs. The first miss had three real causes, and each was found because the number was not raised.
- A small web-only ship: no image was built and the repository was public for six minutes.

## For the next phases

- Time a fixed set of tiles before and after every staging measurement, and write both down with it.
- Ask the other sessions for quiet on this Mac and on staging first.
- The first tiles are 2.7 MB. Phase 8 (cartography) should make them smaller: that is what still slows a visitor on a poor connection.
