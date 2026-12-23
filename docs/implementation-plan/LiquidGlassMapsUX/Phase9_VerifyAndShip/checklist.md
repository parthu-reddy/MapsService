# Phase 9 checklist

Pitfalls: CP-009, CP-046, CP-095, CP-102, CP-110, CP-111, CP-113.

Each line is one work package: ID, model, what it waits for, and what it delivers. Rules: [EXECUTION.md](../EXECUTION.md).

- [x] **P9.1 · Sonnet** (after P8.10): List which main checks in `validation.md` already passed on the same code, and which are left.
- [x] **P9.2 · Sonnet** (after P9.1): Run the ones that are left, once. Report failures; do not edit product code to make them pass.
- [x] **P9.3 · Opus** (after P9.1): List with a script every acceptance manifest that pins a changed file, as journey changed or bytes only.
- [x] **P9.4 · Sonnet** (after P9.2, P9.3): Mark the receipts whose journey changed as out of date, not passed. Do not rerun their procedures unless the user asks.
- [x] **P9.5 · Sonnet** (after P9.3): Rebind the bytes-only receipts with `rebind_ledger.py`. Run its `--check` first and keep both outputs.
- [x] **P9.6 · Opus** (after P9.4, P9.5): Check the receipts and record the new ledger count with its reason. It will drop by the receipts marked out of date.
- [x] **P9.7 · Sonnet** (after P9.6): Ship and check staging with the skills. Measure after the deploy and print the
      before-and-after table.
- [ ] **P9.8 · Sonnet** (after P9.7): Record physical-device gaps as open, update the deployment record, and run
      `archive-and-cleanup` when idle.
- [ ] **P9.9 · Opus** (after P9.8): Final review against plan §5, `PROGRESS.md`, lessons to COMMON-PITFALLS, and a
      summary with screenshots for the user.

## Record, 23 December 2026

**P9.1, P9.2, main checks.** All were run after the last code change, so none was repeated. In the preview: desktop, dark, phone, account with a stand-in,
no type-ahead, remove, offline, Firefox (phase 8 record). `shell.spec.ts` names removed controls, so the phone and Firefox visits of
`staging_main_checks.mjs` took its place.

**P9.3 to P9.6, acceptance passes: 407 of 507 count today, 491 before.** Nothing failed; 84 passes describe a page that no longer exists.
- `node scripts/testing/ui_receipts.mjs 67a87e301 --evidence MAIN_CHECKOUT` follows each old browser test through its helpers and finds the controls that are gone.
  72 receipts do not say which tests they ran; the reading of each, with its reason, is in `execution/maps-priority/ux-out-of-date/readings.json`.
- 41 are in the ledger of 168. 43 are older and now have rows there, so the ledger has 211 rows and the total stays 507. Status `out_of_date`, set by `record.py` beside the readings.
- 61 receipts changed in bytes only and are rebound. 46 wait: the evidence drive is mounted but answers with an input/output error.
  P14-T021 is not rebound, because its snapshot would repeat a server address. Outputs: `execution/maps-priority/ux-out-of-date/logs/`.

**P9.7, ship and live checks.** `d03315f5f` shipped in 365 s (publish 201 s, deploy 56 s). Live, once each: 26 of 26 on desktop light and dark, phone (emulated),
Firefox and offline, and 3 of 3 for the sign-in form. `stack.py status`, `images` and `verify` pass. Pictures: `evidence/ux-live-checks-20261223-2`.

Speed on the live site, median of 3 loads, same Mac as phase 1 (`evidence/ux-speed-20261223`, `ux_baseline.mjs --loads-only`):

| | Before (phase 1) | Now | Limit |
| --- | --- | --- | --- |
| First map tile asked for, desktop, first visit | 12.4 s | 2.9 s | 3.0 s |
| First map tile, desktop, repeat visit | 9.7 s | 0.7 s | 1.5 s |
| Map loaded, desktop, first visit | 13.8 s (ready) | 4.4 s | 5.0 s |
| First map tile, phone, first visit | 10.6 s | **3.4 s, missed** | 3.0 s |
| First map tile, phone, repeat visit | 10.4 s | 0.9 s | 1.5 s |
| Map loaded, phone, first visit | 11.2 s (ready) | 4.7 s | 5.0 s |
| Moving, zooming, turning, desktop | 60 frames a second | 60, 59, 60 | 55 |

The phone's miss: the first answer took 0.9 to 1.6 s and the files up to 1.2 s more, at sizes within their limits (387 of 410 KiB). That fits a slow connection, but one run
does not prove it. Phase 3 measured 2.0 to 2.4 s.

**Not tested, by the testing rule:** real iPhone and Android phones, VoiceOver and TalkBack, desktop Safari, the five-browser suites, Studio and private search with a real account,
choosing between several routes on the live site, and the 84 procedures above on the new page.

**P9.8 is open for its last part only:** `cleanup.py --docker` refuses while another test process runs on this Mac, and the evidence cannot be moved until the drive can be read.
P9.9 waits for P9.8; the review itself is this record.

## Notes for the lessons file, which follows when P9.8 is done

- **Count what a rebuild makes out of date before it starts.** 84 of 491 acceptance passes used controls that are gone. Phase 1 had listed only the
  receipts that git tracks; 43 of the 84 are older and are kept on this Mac only.
- **A pinned file is not a used file.** 72 receipts named browser files without saying which tests they ran, and had to be read one by one. A receipt
  should record the titles of the tests that prove it.
- **The rebinding tool skipped deleted files.** It called them "other" and left them. A deleted source file is recovered from history like a changed one.
- **A snapshot can copy something private.** Rebinding P14-T021 would have repeated a server address, so it was undone. Scan evidence like source.
- **A scan that crashed did not stop the push**, because the commands were chained without checking it. The scan was repeated and was clean. Run the
  scan as its own step and read its result first (CP-144).
- **A tick can wait for a decision that its own line does not need.** P5.12 waited for the type-ahead answer although P5.7 says to go on without it, so
  finished work looked open.
