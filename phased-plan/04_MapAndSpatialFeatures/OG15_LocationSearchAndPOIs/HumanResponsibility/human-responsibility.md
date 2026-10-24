# Future English relevance corpus review — parked

**21 October 2026:** the user limited W04 to English and parked further language
work. A later direct continuation authorised W05 implementation; it did not
resume this corpus gate. This is a retained future acceptance dependency, with
**no immediate human action requested**. Existing OG02 source follow-up remains
parked separately.

P11-W04 full quality acceptance and the original P11-T008/T010 obligations need
at least 1,000 independently judged English queries on admitted supported data.
The 38 agent-authored queries are engineering fixtures and are not independent
reviews. No other language corpus is currently requested.

When the user resumes this gate:

1. Use admitted owned source data and record its source/release SHA-256 and the
   supported geography matrix. Source rights/admission remains with OG02/OG06;
   do not treat reviewed search judgments as source admission.
2. Prepare at least 1,000 distinct independently judged acceptance queries,
   covering each supported English geography and exact PIN/coordinate,
   name/address, one-edit typo, same-name ambiguity and unknown/negative cases.
   Keep development and acceptance queries disjoint; do not pad with casing,
   whitespace copies or generated variants presented as independent review.
3. A reviewer other than the query author must freeze relevant typed source IDs,
   expected canonical dispatch/errors, source state context and judgment rationale
   before seeing the tuned output. Retain reviewer/author identity, UTC review
   date, judgment record and SHA-256. Do not include credentials or private queries.
4. Place a version-1 corpus and the independent judgment records in `resources/`.
   Use `tests/fixtures/discovery/english-corpus.json` as a format reference;
   retain planned targets (100% exact, MRR@5 >=0.85, recall@5 >=0.95,
   one-edit typo recall >=0.80) and all supported geography/English strata.
5. Agents receipt/hash the original upload, verify the review separately from
   data admission, record any copy destination/hash, and run the reusable quality
   evaluator against actual candidate observations. Weak/missing strata cannot
   be hidden by aggregate scores. Runtime limits need measured review before
   extending the current tiny synthetic dictionary to a larger admitted source.

Required outputs: original corpus JSON, independent judgment records, supported
geography matrix, source/release identity and reviewer attestation. Their absence
blocks full W04/source quality acceptance, not completed English fixture tooling.
Non-English relevance and this independent corpus gate stay parked until a new
request. Authorised maps implementation continues separately.
