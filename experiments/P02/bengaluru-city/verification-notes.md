# Isolated Bengaluru preview — 25 October 2026

Status: local desktop browsing verified. Main plan, milestone dependencies,
acceptance checkboxes and the earlier tiny actual-source preview are retained.
This user-requested preview has its own checklist and execution evidence because
it is not an additional milestone or a source/India/production acceptance.

- [x] Inspect source owner, OG03 plan/validation and existing browser bodies.
- [x] Record bounded resources, coverage/reuse and runtime preflight.
- [x] Pass authored tiny reference-closure extraction control.
- [x] Extract buffered Bengaluru source with zero missing references and hashes.
- [x] Measure a small actual-source tile pilot before the city build.
- [x] Build and independently verify zoom 8–14 city archive within limits.
- [x] Decode all 1,020 maximum-zoom tiles; check four distant neighbourhoods
      plus an independently retained named-building checkpoint.
- [x] Serve five sampled tiles byte-identically from the readonly native archive.
- [x] Pass Chromium and Firefox rendered navigation/building/name journeys.
- [x] Review a retained building/name screenshot and retain first failures.
- [x] Publish loopback preview URL and record active resource ownership.

Implementation/commands:
[preview README](../../../experiments/P02/bengaluru-city/README.md).
Preflight and execution:
evidence/P02/bengaluru-city-preview/20261025T121315.848576Z/preflight.md
and completion.json in that directory.

Existing map.spec.ts covers the tiny authored and Cubbon Park fixtures; it does
not cover regional navigation or building names. The separate city journey
reuses the locked browser configuration and diagnostics, and the already-built
readonly city archive. It uses real rendered controls and temporary profiles.
No application state is injected, and no existing assertions are weakened.
Selected native, HTTP, TypeScript/style and two desktop browser checks are
appropriate for this isolated preview. Broader application/milestone acceptance
was not run or claimed. Physical devices and the user's app inspection
permission issue remain unverified.

Applied CP-002/005/006/009/010/018/023/029/030. Retained failures distinguish:
macOS time-wrapper refusal after successful extraction; pilot bookkeeping path
failure after successful native build; setup context/initialisation mistakes;
command-sandbox Chromium launch refusal; ambiguous status locator; and the
first city-overview timeout. Independent archive checks do not relabel failed
wrappers. The final overview skips an unnecessary second initial camera load
and delays local-road drawing until zoom 13. Both desktop journeys then pass
under the original seven-second assertion timeout.

Measurements: full extraction 468.854 seconds, peak worker RSS 1.76 GB; pilot
native build 17.114 seconds, peak cgroup 1.39 GB; city native build 37.220 seconds,
peak cgroup 2.07 GB under 3 GiB; archive 44,359,680 bytes / 1,387 tiles.
Final two-browser journey run: 44.144 seconds, two passes, no skips/retries.
Source naming/completeness limitations, absent directions/traffic/full geocoder
and thematic-layer scope are visible in the preview/README. No whole-unit
lessons file or whole-unit completion claim is created.
