- The fake docker's container ids shared their first 12 characters, so id matching looked broken; fake ids must differ
  in the prefix the code compares.
- A recorder fixture sample on an action boundary put a ready replica in the unready window.
- The node test server has no idempotency receipts, so a replay test without them would only have shown failure.
  The receipts are added in the test, and the server without them is kept as the negative case.
