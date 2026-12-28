# Phase 5: mistakes and improvements

The local part, 27 December 2026. The ship, the live journeys and the iPhone check are open; add their lessons here.

- **The first signed-in journey found what 487 unit tests did not.** The map slid at sign-in and at each reload with a card open (CP-168). A journey that reloads and signs in belongs beside the first change of a layout, not at
  the end.
- **The size of the first load was looked up last.** It was 15 KiB over by then, and the search code had to be split when it was finished. Weigh the build in the phase that adds the code.
- **Moving code to load later opened a gap:** a save could have been sent after sign-out, because the wait for the code came before the signal was taken. The signal is now taken first, and a test holds it.
- **Old browser tests were ported by reading only.** Real runs then found five stale expectations in the signed-in journeys: where a shared link's middle lies, the place's name (now the card's title), the heading "PIN code",
  an empty search bar for someone who opens a shared place, and a café chip inside the search. Type checks and listing prove nothing about them.
- **One edit during a run spoiled a passed journey.** The runner hashes its specs and refuses a run whose inputs changed. Leave `tests/e2e` and `apps/web/src` alone until it ends.
- **A test failed because of how it was started.** `test_public_ingress` sends itself an interrupt, which a shell's background job ignores: start that suite in the foreground.
- **Seen, older than this work, not changed:** the service of private areas takes two requests at a time. A save at the moment the page checks its access again makes three, and the page then hides the saved areas with "cleared after
  access changed". Seen once in 233 reads.
- **Seen once, not explained:** one 503 for the saved places, right after a fresh stack said it was ready. 155 later reads all answered 200.
- **Two waiting loops waited for each other,** because each looked for a command line that both contained. Wait for the process that was started, not for a text.
- **The keyboard could not reach Account.** Tabbing into the search field opened it, and an open bar has no Directions and no Account button. No unit test or visit used Tab; the older keyboard-only journey of the saved areas did.
  The field now opens on a press, a letter, Enter or the down arrow, and Tab passes it by. A control that opens on focus needs its Tab order walked once.
- **Two stop fields blurred the card they stand on.** With the bar always there the page had five glass surfaces on the directions level, one over the limit. The check now names them when it fails.
- **Two assertions could never pass or never fail.** One looked for a line that only a routing service brings, in a fixture without one. The other looked for the word "Home" in the recent searches, which would have held the
  place's public name. Put the fault in before believing a check: the second passed with it.
- **"Fixed" was said of one half of a fault.** The slide at reload was closed for what the page keeps, not for how it opens (CP-168). The older road test showed the rest: its link was 0.0085 degrees off after a reload. The first guess,
  the private view of Studio, was a real fault too but not this one; only a printed trace of each step told them apart. A number that is off by a known size, here half a card, is a fault in the page until shown otherwise.
- **A fault that does not compile proves nothing.** One fault run of the reload check failed at the type check, before any test ran. Read why a fault run failed, not only that it did.

## The ship, 27 December 2026

- **The check after the ship had lost its reference.** Its file of recorded route lengths went to the archive drive that morning. The check caught the error, kept only its class name and printed the six checks it never
  reached as FAIL, so they looked like broken routes. Files that `config/deploy` names must not be archived, and a check that did not run should say so.
- **A new limit made an older check impossible.** The gateway's budget for directions (120 a minute for a client, 30 at once) refuses the speed check, which sends 125 in about 15 s. Search for the callers of a path, checks included, when it gets a limit.
- **Time away:** suggestions about 2 min 50 s, PIN codes about 30 s. The release service refuses suggestions from the moment the index starts to change until its restart.
- **The plan named four restarts; there were five.** `valhalla` restarts whenever the national files change, even if only the type-ahead index did.
- **`"$S:refs/..."` in zsh is not a branch name:** `:r` cut the end off the commit, so the first push failed, and the comment went out before the commit. Write `${S}:refs/...`, and stop after a failed push.
- **`mv` into the app's own folder hung** without a message. The older plan copy is in `.tools/superseded` of the main checkout instead.

## The rerun of 28 December 2026

- **The design shipped with three faults that its own journeys had not found** (CP-170 to CP-172). The older suites found them within a day. Run the suites a design touches before its ship, not after.
- **Two first explanations were wrong** and were taken back: a "race in the test tool" was a real fault in WebKit, and a "sign-in time limit" was the test's own open sessions. Measure before naming a cause.
- **A check was called complete that was not.** P06-T020 needs a switch; without it the journey passes and leaves the comparison out. Only the recorder noticed. Try the recorders before saying that everything has passed.
- **Editing a test file makes earlier runs unusable for a review,** even those of other tests. Make all edits first, then run what counts.
