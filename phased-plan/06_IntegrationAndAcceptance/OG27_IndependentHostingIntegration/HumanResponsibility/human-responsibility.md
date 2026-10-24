# OG27 — Physical-device acceptance input

The maps implementation continues independently. No immediate upload is needed
to implement the public client. The physical-device gate is **missing evidence**,
separate from local browser/emulation validation and from source admission.
Existing OG03 device requirements remain open; this record supplies OG27's exact
performance/recovery outputs when the device acceptance stage is scheduled.

1. Use the then-current pinned client, public style/archive URLs and recorded
   build hashes. Record device model, OS, browser/version, GPU, available memory,
   viewport/DPR, power/thermal state, network shaping and UTC time. Use an agreed
   mid-tier Android and iPhone profile plus the adopted desktop comparison.
2. Run the recorded viewport workload against dense, standard and empty views;
   retain the full required feature reference oracle. Measure cold/warm usable
   viewport time, rapid pans/zoom/style changes, request queue/cancellation,
   frame-time distributions and observable browser/process memory. Apply the
   adopted workload/network settings and ≤33 ms mobile p95 frame target from
   `config/contracts/workloads.v1.json`; do not substitute headless measurements.
3. Exercise graphics unavailable/context loss and recovery through rendered
   Retry. Verify current view and authorised form/draft state. Authenticated
   private-overlay actors run only after their deferred implementation is ready.
4. Place the device/workload inventory, raw frame/request/memory data, capture,
   browser console and results in `resources/physical-devices/`. Include exact
   commands/actions, expected/observed results and unavailable measurements.
   Do not include credentials, private location history or account cookies.

Required outputs block full P06-T033 performance acceptance and device portions
of P06-T031/full P06-W06/OG27 closeout. Private actors and protected overlays
remain agent-owned deferred integration, not a requested human workaround.
Agents will hash and inspect supplied files before marking receipt, then assess
validation/admission separately. Original uploads will remain preserved.
