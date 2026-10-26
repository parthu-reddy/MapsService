# Exact Kaggle version bytes confirmed — 26 October 2026

The human already supplied the Kaggle download origin earlier today. That input
is provided, as recorded in kaggle-origin-confirmation-2026-10-26.md. The current
session initially described that too broadly as missing publisher/version binding;
that wording is corrected. No repeat explanation or upload is requested.

A normal unauthenticated public version-1 download returned HTTP 200. Its ZIP
contains exactly `All_India_pincode_Boundary-19312.geojson`, 90,323,809 bytes.
Streaming the member without parsing geometry produced SHA-256
`fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947`,
exactly matching the preserved upload and its prior intake. This closes the
previous remote-byte-equality gap for the **Kaggle distributor version 1**.
The 22,265,583-byte acquired ZIP is retained separately under evidence; the
human upload, immutable original and selected/held input policy are unchanged.

- Public download: https://www.kaggle.com/api/v1/datasets/download/amannaik247/all-india-pincode-boundary?datasetVersionNumber=1
- ZIP SHA-256: `a5b32f32b94d43c0b8880a3e1dc430b1f7d252d767e1755cb2f4a5eeaa628638`.
- Evidence: `evidence/P01/kaggle-version-byte-review/20261026T034715.715091Z/report.json`.
- Elapsed: 4.331 seconds; no geometry parsing, application tests or admission.

Kaggle's distributor CC0 claim was already captured. Upstream authority,
source-effective date, applicable terms and technical/geographic quality remain
separate agent review work. The separate directory CSV is not identified by this
boundary-file download. Eventual source/coverage/operator decisions remain with
their existing gates. This is a receipt clarification and new byte verification,
not a production admission or new human action request. The historical earlier
note/report are preserved at their exact original bytes and scope.
