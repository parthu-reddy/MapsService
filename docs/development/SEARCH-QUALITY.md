# English search relevance candidate

Direct user scope on 21 October 2026: park further language work, use English
only, finish this last work item and stop. Existing W03 presentation evidence is
preserved; this work does not implement another language or activate autocomplete.

`python3 scripts/searchquality/probe.py` reuses all twelve discovery/native policy
inventories, builds the English dictionary from the same acquired OSM projection
and sealed local Nominatim index, and compares native and English candidate
responses over real first-party HTTPS. The 38 frozen queries cover two synthetic
geographies, name/address/typo/ambiguity, PIN/coordinate dispatch, unknowns and
negative controls. Development and acceptance query splits are disjoint; they
share tiny source entities and do not establish geographic generalisation. The
judgments are explicitly self-authored fixtures, with zero independent reviews.

Go owns the search implementation. `NewEnglishIndex` is operator-only, immutable
and source/prepared/index bound. `Service.English` opts an inactive composition
into `english-source-one-edit-v1`; nil preserves native ranking. Product services
remain unmounted. There is no caller-provided dictionary, provider URL or policy.
Native identity/canaries must pass before either exact or typo candidates can be
returned. Engine outage remains unavailable; independent PIN/coordinate dispatch
continues. No private records or runtime database writes are added.

The dictionary indexes ASCII source names and English alternate names, explicit
source state context and exact house-number/street strings. Lowercase, spaces
and commas are normalised; unsupported scripts retain native search. Name typo
matching allows one insertion/deletion/substitution for strings of at least five
characters, with no digits. House-number/street address aliases are exact-only, and digit-bearing queries never get fuzzy correction. Prefix search,
transpositions, translations and geographic inference are not added. Native
results are bounded at 50 before reranking. Exact source matches rank first,
then native unmatched candidates in original order, then one-edit source matches;
source matches use stable typed-ID ties. Nothing auto-selects a result or claims
certainty. Source labels/addresses and unassessed interpretation are preserved.

The tiny candidate accepts at most 1,000 source features, 4,000 aliases and
64 MiB of deletion-key/term/ID payload. Query candidates are deduplicated and
capped at 128; excess returns `SEARCH_REFINEMENT_REQUIRED`, rather than silently
truncating by arbitrary dictionary order. These are engineering limits, not a
measured India-sized service. Each candidate is fetched through the existing
read-only store and whole canonical-geometry coverage check. The existing HTTP,
SQL, timeout, cancellation and response-size limits still apply. No source or
active release is published. A response identifies its optional ranking policy.

The independent Python evaluator is offline source/contract engineering, not
an application service. Reusable command:

```sh
python3 scripts/searchquality/evaluate.py \
  --corpus tests/fixtures/discovery/english-corpus.json \
  --observations evidence/P11/quality-runs/<run>/results/quality-observations.json \
  --output /tmp/english-quality-new.json
```

It binds corpus/source/index identities, rejects missing/duplicate observations
and duplicated normalised queries across splits, independently verifies exactly
one Unicode edit for typo cases, and reports each query result and every declared
geography/language stratum, with separate development/acceptance and aggregate
reports. MRR@5 uses the first relevant rank; recall@5 is the fraction of judged
relevant identities in the first five, so ambiguous multi-result queries cannot
pass from one returned identity alone. Unknown/negative cases are scored
separately and cannot inflate relevance. Operational failures are reported and
fail their stratum; missing strata/classes are blocked. Targets inherited from
the plan are exact accuracy 100%, MRR@5 0.85, recall@5 0.95 and typo recall 0.80.
Negative controls additionally require 100% for this engineering fixture.

A synthetic metric pass never passes W04's full acceptance: at least 1,000
independently judged English queries, actual admitted data and source/reviewer
review remain separate. Even declared review metadata cannot automatically admit
a corpus. Future independent reviewers should judge results without inspecting
native/tuned output first, freeze query splits/targets and retain judgment-artifact
hashes. Non-English work is parked. Real corpus/source follow-up is recorded for
later; no immediate human action is requested. Rendered search/route selection
belongs to W05 and is not claimed by this native/API work. Work stops after the
English item, as requested; no next implementation task is automatically started.
