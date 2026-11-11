# Portable historical regression inputs

These are hash-bound projections of the retained **synthetic** November 1 and
October 26 engineering witnesses. `provenance.json` records each original path,
full original file hash, retained fields and committed fixture hash. Candidate
source bytes are exact and compressed; the test reconstructs all 22 original
native candidate files and checks every original pre-export hash.

No audit assertion was removed. The unit tests still reject corrupt HTTP 200,
stale release, changed user tables/source/retry counters, missing map populations,
unknown runtime failure and altered reconstructed candidate bytes. These files
make those pure regression checks runnable without ignored runtime directories.
They are **not** canonical acceptance receipts, a new native execution, source
admission or production evidence. Original evidence remains untouched.
