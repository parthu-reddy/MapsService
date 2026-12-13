# Phase 1 — Oracle harness

- **Generator**: `scripts/performance/mixed-public-load.mjs` gains a staging mode (HTTPS to Caddy on loopback with the
  public host name, trusting exactly the installed origin certificate, host name checked; tiles under `/public/` with
  the asset service's own release header). The local loopback mode is unchanged.
- **Controller**: `scripts/performance/p13_oracle.py` drives the VM over `remote.py`: upload (pinned Node, runner,
  cross-built `maps-engine-build`, P04 prepared input and fixture policy), pull the pinned 3.9.1 candidate image,
  record active data, capture expected answers (D2), run readiness → baseline → healthy → exhausted → recovery, record
  active data again, evaluate every original assertion, remove everything labelled with the run.
- **Evaluation**: `evaluate()` is pure and names each original assertion.
