# Phase 6: mistakes and improvements

## Result

A bad commit is stopped on this Mac before anything starts on GitHub, `ship.py --plan` says what would ship, `--status` says how a ship stands, and only one ship runs at a time.
Five of the six checks pass. **`preflight_quick` missed its target:** 101.4, 105.6, 107.5, 111.8 and 119.6 s, median 107.5 s against 75 s, on a Mac that other sessions also used.
`same_verdicts`: 982 verdicts unchanged and 142 new defects caught.

Not tested: six `p14_phase1` defects (they start root containers on the Oracle Maps server), the plan step and the measurement guard against the real server, and a ship.
Browser measurements hold no lock, so a ship cannot see them.

## Mistakes

- **The preflight's tests grew until they broke its own target.** Each package added tests that start a real process, and nobody timed the whole until the end. Time the preflight
  after each package that adds deploy tests.
- **More files at a time did not help.** 4: 98.6 s, 6: 82.7 s, 8: 95.2 s with one foundation test failing. The processor was already full, so the tests must cost less. The largest
  costs are 164 Python starts of `settle`, 106 bash rollouts and 936 git calls.
- **A test called a stopped process still running.** macOS keeps a killed grandchild for up to 21 ms before it disappears (28 of 1,500 tries). The checks now wait up to 10 s for it.
- **A ship would not have seen a build calibration on the server,** because its containers carry another label. Found in review, with a planted defect added.
- **Timed runs beside other sessions** gave numbers that could not be judged. Time alone or not at all.
- **Closing the phase was too wide.** Every defect of the repository ran again for about two hours. The user then limited testing to the few main things.
