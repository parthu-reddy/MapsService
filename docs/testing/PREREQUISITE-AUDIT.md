# Audit prerequisite evidence before reuse

Check selected **canonical manifests** without launching their tests:

```sh
python3 scripts/testing/audit_prerequisites.py \
  evidence/P00/P00-W05/manifest.json \
  evidence/P02/P02-W01/manifest.json \
  evidence/P03/P03-W01/manifest.json \
  evidence/P03/P03-W02/manifest.json
```

The command reuses the existing maps-review canonical verifier. It checks the
passed status, schema, UTC interval and every declared input/artifact SHA-256.
Shared unchanged files are hashed once per invocation, with a final stat/digest
stability check. Missing, changed, malformed, failed or duplicate selections
produce a nonzero result and a retained report. Paths must stay within this
workspace; selected manifests must be inside `evidence/`.

Every invocation writes a new `evidence/P03/prerequisite-audits/<UTC>/report.json`.
`--output evidence/<new-directory>` chooses a new destination. Existing output
directories are refused. Reports retain manifest digests, commands, intervals,
scope, limitations, all observed digests, errors, duration and hash-cache counts.
Raw runner reports have different schemas and are refused; select their owning
canonical manifest. Reports and original sources are never rewritten.

A pass establishes integrity of the **declared bytes at audit time**. The owner
must still map assertions, verify that the declared dependency/toolchain closure
is complete and current, review environment and isolated fixture requirements,
and retain the acceptance gates in [AUTOMATION.md](AUTOMATION.md). Recheck after
concurrent changes. This command does not decide reuse, skip tests, execute
recorded commands, refresh an old result or establish product acceptance.

The first real four-manifest audit checked 8,914 declared references while
hashing 4,520 unique file versions (including two verifier sources), in 1.077
seconds. This measures this integrity audit only; it is not a browser-suite
speedup or an equal-workload timing comparison. [Evidence and retained failure](../../evidence/P03/prerequisite-audit-development/20261023T084316.651890Z/README.md).

Run the distinct CLI contract checks and its reused verifier's regression:

```sh
python3 -m unittest discover -s tests/contract -p test_prerequisite_audit.py -v
python3 -m unittest discover -s tests/contract -p test_maps_core_review.py -v
```
