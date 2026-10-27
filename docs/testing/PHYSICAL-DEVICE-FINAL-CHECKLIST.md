# Final physical-device testing instructions

Use this separate checklist only after implementation, browser acceptance and
Java integration finish. Use an authorised test account and prepared HTTPS build.

- [ ] Record build/release IDs, device model, OS/browser version, viewport/DPR and UTC times on one supported Android phone and iPhone.
- [ ] Pan/pinch/zoom, select PIN/POI/road, change styles and inspect readable labels, attribution and touch targets.
- [ ] Draw/edit a polygon and hole; save/reload; compare canonical geometry. Repeat at the declared supported complexity.
- [ ] Rotate, resize, background/resume and interrupt the network while a route is selected and a form is unsaved; check state recovery and coordinate alignment.
- [ ] Exercise location allow/deny/revoke, unavailable/stale/inaccurate fixes and manual continuation. Check uncertainty/freshness without retaining personal location history.
- [ ] Complete browse/search/routing/area/metadata workflows with VoiceOver on iPhone and TalkBack on Android. Check announcements, focus return, errors and absence of traps.
- [ ] Run a sustained pan/zoom/style/edit session; record frame-time/long-task observations, memory/GPU symptoms, thermal behavior and elapsed duration on each device.
- [ ] Exercise real-device WebGL loss/recovery where supported and record an explicit limitation otherwise.
- [ ] Sign in through Java identity, use authorised private data, log out and revoke/disable the test session; check background/resume exposes no private state.
- [ ] Save expected/actual results, failures and screenshots/recordings with build identifiers and SHA-256 hashes. Exclude credentials, cookies and personal location history.
