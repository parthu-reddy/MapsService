# Phase 6: mistakes and improvements

- **Two branches that each passed did not work together.** One raised the list of files the page requires, the other tested against the live
  bundle. The first joint browser run showed no map. Run the main checks on the merged result, never only on the parts.
- **The ship settings still pinned the old map bundle,** and no test said so. `stack.py` now refuses such a bundle (CP-142).
- **"Gateway first" was written down before anyone read the deploy order.** One deploy starts the gateway near its end, so it took two ships.
  Read the start order (`service_inputs.py waves`) before promising one.
- **The check that opens a park's directions fails,** because a park's centre is more than 50 m from a road. Test with a place beside one, and
  keep the fault listed until routing accepts such places.
