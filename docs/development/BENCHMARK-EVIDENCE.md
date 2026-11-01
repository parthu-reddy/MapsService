# Reproducible benchmark evidence

Run the complete local diagnostic with an unused output directory:

```sh
python3 scripts/performance/probe_benchmark.py --output evidence/P14/benchmark-runs/UNIQUE-RUN
```

The runner pins Node24.16.0 and records its executable hash, Git commit,
every executed first-party input hash, source snapshots, configuration, data,
seed11, command, clock window and actual host context. Dirty worktree source
hashes identify the executed code independently of the commit. The client and
server share the same host. CPU/RAM quotas are explicitly unenforced; the worker
has a128MiB Node heap,30second command deadline, one request at a time,
1second request deadline and16KiB response bound. There are two retained
warmup observations and12 measured requests per run.

The same fixed request order runs as A and A-repeat, followed by B with only
server delay changed from0to40ms. Compare the declared median-latency effect;
HTTP sample timings are naturally variable. Two additional runs return an
incorrect body and a forbidden private visibility header. Every response hash,
safe visibility classification, elapsed sample, failed result and successful
result remains in the new directory. These are synthetic public fixture values;
private payloads and credentials are absent. Owned listeners close on completion
and normal cancellation. The runner creates no Docker service or runtime export.

The reusable evidence gate independently recomputes request identities, body
hashes, public visibility, complete latency populations and nearest-rank
percentiles. It refuses missing inputs, changed artifacts, altered summaries,
unsafe paths and correctness/security failures even when latency is attractive:

```sh
python3 scripts/performance/benchmark_evidence.py evidence/P14/benchmark-runs/UNIQUE-RUN/A-index.json --output evidence/P14/benchmark-runs/UNIQUE-RUN/A-reviewed.json
```

Exit0 means evidence is eligible for the declared local diagnostic. Exit2 means
refused evidence, and exit1 means output could not be created. The output cannot
overwrite a previous decision. Eligibility never grants a Maps throughput,
regional deployment, production or final-release capacity rating. Those require
the complete applicable P14 source/workload/operator and rated/soak/server/client
procedures. In particular, a short diagnostic is not the rated/soak precondition
for P14-T023.

Affected regression commands:

```sh
node --test --test-concurrency=1 tests/performance/benchmark.test.mjs
python3 -m unittest discover -s tests/contract -p test_benchmark_evidence.py -v
```

The arrival-generator fault suite remains separately owned by
`tests/performance/load.test.mjs`. Its source and behavior are unchanged by this
evidence tool; the existing histogram helper is reused.

For the independent original four-topic source-semantics review, use:

```sh
python3 scripts/testing/review_source_semantics.py --output evidence/P15/source-semantics/UNIQUE-RUN
```

That review snapshots its current source/decision/state records, audits selected
canonical topology/routing proofs and records explicit unmet source/performance
obligations. It does not complete those features, admit data, enact a proposed
semantic amendment, reopen Java services or approve the full final dossier.
