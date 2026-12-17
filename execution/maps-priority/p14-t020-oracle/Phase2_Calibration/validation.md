`record.py <RUN> --check` prints a verdict with `problems == ["not_the_full_drill_stage", …]` only for the stage, every
gate judged. Not verified before this run: whether the gateway's and release service's pooled connections ever send
traffic to an added replica (gate g3 decides).
