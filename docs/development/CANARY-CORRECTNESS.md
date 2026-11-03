# Mandatory correctness canaries

`internal/canary.ExactJSON` is a bounded fail-closed probe decision. It requires
HTTP200, the exact expected release header, valid bounded JSON and every field/
array/value of a separately frozen canonical JSON oracle. A changed path,
inserted private field or stale release vetoes promotion despite healthy latency.
This helper does not publish a release, grant deployment authority or rate load.

The owned native release fixture freezes an actual source-pinned directions
response before injecting faults through a separate HTTP proxy. Only the
calculation timestamp and server selection token are explicitly normalized;
route geometry, directed edges, distances, duration, identifiers, source/profile/
coverage and other fields remain mandatory. A second healthy native calculation
must match before the negative faults run. Separate requests change the first
native path coordinate, add a private field or change the release header.

After those vetoes, the existing actual corrupt-object/startup-refusal/prior-set
rollback drill restores useful graph/tile/search/postal service and verifies all
acknowledged user-table/grant hashes. Rollback timing includes detection/refusal,
operator-compatible switch, process readiness and useful-response validation.
It is a local owned fixture, not production canary activation or Java sign-in.

```sh
python3 scripts/releasecomposition/probe.py --startup --object-rollback --project chromium-desktop
```

Use `--recovery-only` only when the current compiled host matches the exact
retained full startup/retention receipt. If that identity check refuses reuse,
retain the failure and run the original full fixture. Never relabel an older
binary's proof as current.
