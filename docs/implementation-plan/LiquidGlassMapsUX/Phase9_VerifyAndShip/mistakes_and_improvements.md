# Phase 9: mistakes and improvements

- **Count what a rebuild makes out of date before it starts.** 84 of 491 acceptance passes used controls that are gone. Phase 1 had listed only the
  receipts that Git tracks; 43 of the 84 are older and are kept on this Mac only.
- **A pinned file is not a used file.** 72 receipts named browser files without saying which tests they ran, and had to be read one by one. A receipt
  should record the titles of the tests that prove it.
- **The rebinding tool skipped deleted files.** It called them "other" and left them. A deleted source file is recovered from history like a changed one.
- **Rebinding one receipt can unbind another.** P15-T002 names the receipt of P15-T007, which had just been rewritten. Audit once more after rebinding.
- **A snapshot can copy something private.** Rebinding P14-T021 would have repeated a server address, so it was undone. Scan evidence like source.
- **A scan that crashed did not stop the push**, because the commands were chained without checking it. The scan was repeated and was clean. Run the
  scan as its own step and read its result first (CP-144).
- **A tick can wait for a decision that its own line does not need.** P5.12 waited for the type-ahead answer although P5.7 says to go on without it, so
  finished work looked open.
- **A blocker was a design choice.** P5.7 waited for a build machine because the index was read from a search database. The same index comes from two plain files in minutes on this
  Mac. Before asking for a machine, ask whether the step needs it.
- **A new page was checked against an old server.** With suggestions switched on by a stand-in, the page sent a new search parameter that the live server refuses, and the PIN check
  failed. The stand-in must cover everything that the switch turns on.
