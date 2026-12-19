- The guard, the listener detector and the policy procedure's placeholder were each wrong only against the real VM; fake-docker
  tests passed. Rehearse a new procedure end to end once before the run of record, and read the real log format first.
- A failed fetch let cleanup delete a finished run's data. collect_stage should keep the VM run folder when a fetch fails.
- The first policy thresholds assumed every service's CPU scales with load; edge's does not. Check the signal at two load
  levels before calibrating on one.
