- The fake docker's container ids shared their first 12 characters, so id matching looked broken; fake ids must differ
  in the prefix the code compares.
- A recorder fixture sample on an action boundary put a ready replica in the unready window.
- The node test server has no idempotency receipts, so a replay test without them would only have shown failure.
  The receipts are added in the test, and the server without them is kept as the negative case.
- The first policy thresholds were written as if grounded in rated-load CPU; no per-service CPU was recorded. They are
  now calibrated by the rehearsal (K9).
- The first policy load reached 2.5x the rated rate, above what is known to pass.
- Deploy verification kept one line per service, so a healthy replica could hide an unhealthy one.
