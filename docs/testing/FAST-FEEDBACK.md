# Faster development feedback

Use the additive runner during an edit/test loop:

```sh
python3 scripts/testing/run.py
python3 scripts/testing/run.py --package ./internal/postal --package ./internal/spatial
python3 scripts/testing/run.py --suite map
python3 scripts/testing/run.py --suite independent --grep 'dense source'
```

The default runs fresh Go race tests, the foundation and runner Python tests,
map model tests and the web typecheck. At most two independent commands run
concurrently. `--jobs 1` reduces contention on a busy machine. Package selection
narrows Go tests only; the other small checks still run. Dependencies must
already be installed with the project's pinned setup commands.

Browser suites (`foundation`, `map`, `independent`, `assets`, `editor`) delegate
to the existing owned-fixture runners with an explicit `chromium-desktop`
selection. `--project` selects other locked projects; `--grep` selects titles.
Foundation covers both base paths. Map, independent and assets default to root;
add `--base /maps-service/` to test the subpath. Editor selects the editor suite,
not the separate map preview suite. These selections are development evidence,
not a full cross-browser or whole-project result.

Before closing a feature, run its affected native integration checks, full CI
and required browser inventories from [AUTOMATION.md](AUTOMATION.md) and its
owning phase validation. The runner can delegate a full selected browser suite:

```sh
python3 scripts/testing/run.py --suite map --matrix
python3 scripts/testing/run.py --suite map --matrix --base /maps-service/
python3 scripts/dev/ci.py
```

`--matrix` removes the project filter only. It does not run every suite, both
base paths or all phase acceptance gates. A grep remains selective even with
`--matrix`. Existing acceptance commands and assertions are unchanged.

Each invocation writes `evidence/P03/fast-feedback/<UTC timestamp>/report.json`
with actual commands, durations, exits, input/artifact SHA-256 and the delegated
browser report reference. First failures are retained with no automatic retries.
Go uses the existing build/module cache with `-count=1`: test results execute
fresh. Browser fixtures run serially, preserving the existing resource ownership
and cleanup checks. This runner does not reuse old pass results or reset shared
fixtures. Physical devices, data rights, real source coverage and production
readiness keep their separate gates.

Measured on 20 October 2026: the default profile passed in **5.95 seconds**
(64 top-level Go methods, 213 including subtests; seven foundation and six
runner Python tests; five map model tests; web typecheck). The selected map
profile passed **12 Chromium cases in 50.67 seconds** at root. The retained
five-project map baseline passed 60 cases in 243.96 seconds. The 79% shorter
feedback time comes from selecting one browser; these are different inventories,
not proof that the same full workload runs 79% faster. The baseline was reused,
not rerun. [Commands, hashes, preserved failures and limits](../../evidence/P03/test-runtime-optimization/20261020T095204.254607Z/report.json)
include the initial sandbox browser failure and a source-drift rejection.

Before reusing a canonical prerequisite proof, the separate
[prerequisite audit command](PREREQUISITE-AUDIT.md) checks every declared input
and artifact with a shared hash cache. It retains scope and failures and makes
no automatic reuse or test-skipping decision. This does not change the runner
or the mandatory coverage/runtime preflight.
