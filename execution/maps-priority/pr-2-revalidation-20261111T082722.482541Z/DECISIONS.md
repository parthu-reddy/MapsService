# Maps PR #2 acceptance revalidation

The Maps edge and web app at `c30b6c1` were rebuilt in a separate review
worktree. The live test runner accepts an explicit owned Compose project so
the active Maps checkout and local stack can remain available. The review
project used fresh databases and Redis with only bounded synthetic fixtures.
The public tunnel stalled before test execution. The replay used a private
HTTPS origin with the test CA trusted only inside the disposable browser
container. An untrusted Node request was rejected and the same request
passed with the test CA. Browser certificate verification stayed enabled.

P11-T007 failed its named shared-boundary assertion when the product SQL
used ST_Contains. The same browser fixture passed with the restored ST_Covers
image. The browser test now checks the postal click coordinates and the
rendered choices. The existing native request still checks the response
body, avoiding a debugger race when Chromium discards a cached body.
P06-T027 through P06-T029 passed as one grouped rendered journey on the
restored image. The later edit only touched the separate boundary spec. The isolated Compose project and browser were used only
for this validation. The prior receipts are historical and were preserved.

The replays add zero original procedure credits. The counts remain 411/507
scoped passes and 72/168 delivery passes, with 96 remaining, including 32
Maps procedures. Oracle, actual source admission and deployment are separate.
