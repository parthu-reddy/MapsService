# OG06 source and national operator responsibilities

No new upload or immediate action is required for regional streaming engineering.
Existing national/zone PBF uploads remain with OG02; receipt is distinct from
source-rights/quality/admission. Agents continue independent build integration.

Before a national import/build can run:

1. Complete the existing OG02 source-rights and exact-version quality/admission
   review. Reference the admitted PBF SHA-256 and admission receipt in
   `resources/national-source-admission.md`, with reviewer and UTC date. Existing
   uploads/checksums alone do not satisfy this gate. This blocks national input use.
2. After agents produce measured regional build results, review their national
   estimate and target host. Record approved input/inventory hashes, RAM/CPU/disk
   quotas, execution deadline, inactive output location, retention/recovery plan,
   approval decision and UTC date in `resources/national-build-approval.md`. This
   blocks national-size parsing/imports/builds and paid provisioning. Regional
   engineering budgets do not substitute for this approval.

Keep credentials, tokens, keys and DSNs out of these files. No new source copy
was requested or moved by this continuation. Production publication has separate
OG07 responsibilities.
