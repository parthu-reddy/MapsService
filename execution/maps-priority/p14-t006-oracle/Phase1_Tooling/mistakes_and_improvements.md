# Phase 1 (tooling): mistakes and improvements

Observed 17–18 December 2026 (DECISIONS T13–T18). Pitfalls: CP-120, CP-121, CP-122.

## Mistakes

1. **A refusal test with no time bound ran a full 1,350 s stage** once a planted defect let a bad configuration
   through (CP-120). It now stops after 2 s.
2. **Three recorder gate tests missed their planted defects,** and one gate could never fail. Found by the first
   mutation round; each now has a direct test, and the dead gate was removed.
3. **The tooling assumed every unsent offer names an endpoint.** A signed offer picks its endpoint only when it is
   sent, so under saturation the controller's endpoint checks failed by construction (T14).
4. **A 200 whose body timed out was counted as an incorrect answer** (T15), and a write whose answer never arrived
   was assumed not applied (T13, CP-121). Neither showed in rated or soak runs, which answer in time; stress found
   both.
5. **The controller's sample-count assertion assumes an exact 10 s period.** The sampler drifts to about 10.2 s, so a
   1,320 s run takes 129, not 131 (T18). The recorder judges gaps instead. This is still to fix in the controller.

## Improvements

- Every classification that overload creates (unsent, body timeout, uncertain write) needs a fixture row before the
  first live stress run.
