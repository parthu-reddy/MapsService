# Incorporated supplemental crosscheck

**State:** planning corrections applied; application tests remain not run. Original and supplemental plans remain separate. The standalone review folder has been removed after incorporating its useful findings here and in the original plan.

| Finding | Correction in the owning plan | Added planned cases |
|---|---|---|
| SUP-01 — Separate design, implementation and acceptance dependencies | Use the proposed design→implementation→acceptance checkpoints and 70 typed baseline references. Policy/contracts precede local work; infrastructure integration precedes observed-state final proofs; final acceptance consumes evidence. P15-W06 is a decision/authority consumer, never a prerequisite for writing the infrastructure/signing modules. | RS02-T013 |
| SUP-02 — RS15 should require RS05 only when simplified shared polygons are used | Make the edge conditional on uses_simplified_shared_polygon_derivatives. An unsimplified path needs its own documented inapplicability reason plus quality/coverage/performance evidence; it is not a false completed RS05 implementation. | RS15-T013, RS15-T014 |
| SUP-03 — Keep overlapping baseline and supplemental responsibilities distinct | Use the ownership matrix in SUPPLEMENTAL-CROSSCHECK.md. Extend existing contracts and reference their tests; do not fork another grants store, graph builder, release manifest, source ledger or deployment authority. Keep estimates non-additive until the overlapping work is reconciled. | RS02-T014 |
| SUP-04 — Define the trust boundary for security-log integrity evidence | Define independently protected checkpoints or an equivalent reviewed append/retention trust mechanism; verify complete-tail deletion and rewritten-history variants. Separate authorised expiry/holds from unauthorised truncation and avoid claims stronger than the selected threat model. | RS04-T013, RS04-T014 |
| SUP-05 — Navigation needs explicit denied-start, pause/resume and identity-switch variants | Add the three targeted navigation regression procedures below. Keep them capability-specific; the baseline map does not acquire a new navigation launch requirement. | RS07-T013, RS07-T014, RS07-T015 |
| SUP-06 — Circle interchange needs an explicit semantic/geometry disagreement rule | Validate supported semantic revision and rederive/compare under the admitted error contract; reject ambiguity or require explicit conversion to a polygon. A coarse inscribed polygon cannot certify whole-circle coverage. | RS06-T013, RS06-T014 |
| SUP-07 — Optimisation must distinguish exact proof, timeout and static objective assumptions | Specify exact/completed versus feasible-unproved versus deadline/infeasible outcomes. Define the static directed objective and time-context limitation; any traversal-time optimisation needs a separate scoped contract. Add focused tests rather than claim a fleet optimiser. | RS09-T013, RS09-T014 |
| SUP-08 — Detailed display masking must not rewrite canonical postal geometry or replace ACLs | Add both cross-contract procedures below. Preserve internal original geometry and exact adjacency; resolve source admission and public endpoint policy explicitly before release. Never silently clip the canonical inline-neighbour response or treat a geographic mask as a permission grant. | RS15-T015, RS15-T016 |

The new cases cover typed/staged dependency scheduling, both shared-boundary applicability branches, log tail deletion and recomputed local chains, navigation permission/lifecycle/identity changes, circle import/proof errors, exact solver deadlines/static objectives, and display-mask separation from canonical geometry and private access. Each full procedure lives in its owning phase validation file. Original RC proposal IDs map to stable RS IDs in [REORGANISATION.json](REORGANISATION.json).

Original-plan corrections are recorded separately in [its reorganisation manifest](../phased-plan/REORGANISATION.json): 35 owners, preserved milestone context and two final performance-evidence cases. The original work graph now requires final rated proof after tuning.

## Coverage limits

All prior 180 supplemental scenario bodies and 543 original scenario bodies remain preserved. Added cases strengthen known contracts; they cannot certify every possible future defect or external source, legal, operator or production fact. The source report and original prompt remain unchanged. Conditional/optional scope remains explicit and no feature is activated by writing its plan.

## Log integrity reference

The independent trust-anchor and protected retention obligations supplement the existing audit/log contracts. Use the [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) as engineering guidance. Operator-specific retention and legal applicability remain external gates; this crosscheck does not establish a universal retention period.
