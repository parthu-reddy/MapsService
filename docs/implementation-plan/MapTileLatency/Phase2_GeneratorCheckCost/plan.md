# Phase 2: stop the generator spending the service's CPU

**Goal.** Check every tile as strictly as today without decompressing it during the run.

## Why

- The generator shares the VM's four cores with the service. In the slow bursts it uses about 1.5 of them.
- For each tile it hashes the compressed body, decompresses it, and hashes the result. The first hash is already in every row (`body_sha256`).
- The check costs at least 0.23 cores on average and about twice that in the burst. In a real browser this work runs on the visitor's device.
- Estimate: the chance of a slow minute falls from 23–91% to 0–0.3% in all five runs. This is a calculation, not a measurement.

## Design

1. **Readiness** (`p14_oracle.py`, `READINESS`). Ask for each tile with `Accept-Encoding: gzip`. Require a gzip answer, decompress it once, and record
   three values: the compressed hash, the decoded hash and the decoded size. Keep the check on `MAX_BODY_BYTES` against the decoded size.
2. **Generator** (`mixed-public-load.mjs`). Replace the check `gzip_sha256` with `stored_sha256`: the answer must be gzip, carry the right release, and
   have exactly the captured compressed hash. Reuse `row.body_sha256`. Delete `gzip_sha256` and the decompression; every profile changes together.
3. **Decoded size.** P14-T005's recorder reports `decoded_bytes` from the rows. Take it from the readiness capture by case instead, and remove the row
   field.
4. **The latency definition does not change.** It still ends after the check, which is now almost free.

**Why this is as strict.** The same compressed bytes always decode to the same tile, and readiness has checked that decode. Bytes that differ but
decode the same would now fail. None did in 170,934 answers from two runs.

## Consequences

- The generator is part of the measured setup, so results before and after are not directly comparable. State this in P14-T006's decisions.
- `mixed-public-load.mjs` and `p14_oracle.py` are in `WORKLOAD_INPUTS`, which decide whether the recorded P14-T005 result is current. That result is
  already out of date: on 22 December both files, the compose file and several image pins differ from its receipt. This phase changes the generator
  again, so rerun P14-T005 after it, not before.
- `record.py` refuses a rerun when no serving file changed. Phase 1's new images count as a change; this phase alone would not.

**Risk.** The remaining generator cost (receiving and decrypting about 25 MB/s) stays on the VM.
