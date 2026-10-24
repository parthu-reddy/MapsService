# Deferred physical-device and assistive-technology acceptance

Receipt review: 21 October 2026. This carries forward OG03's existing physical
device gap; it does not request source follow-up or unlock identity work. No
immediate operator action is needed for the maps-only engineering slice.

Full P08-T038 needs actual supported Android and iOS touch evidence. P08-T039
still needs assistive-technology review. Browser emulation and native-key tests
cannot supply these observations. Session expiry/account/grant cases remain
deferred implementation work for agents in the identity stage.

When device acceptance is scheduled, the operator must:

1. Make an owned physical Android device with Chrome and an owned physical iOS
   device with Safari available through an approved supervised test arrangement.
   Put `device-access.json` in `resources/` with device model, OS/browser version,
   supported input/assistive technology, confirmation that it is physical, and
   the safe access arrangement. Include no password, token or credential.
2. Let the agent prepare an isolated fixture and an approved connection method.
   The current loopback-only test fixture is not reachable from a phone as-is.
   Do not expose anonymous private writes, disable browser security, or treat
   session injection as a journey. Record the exact served source/build hashes.
3. With the agent, run the 551-position, two-part/one-hole workload and actual
   drawing/selection or the tested coordinate alternatives. Edit a hole, save,
   load/export, switch style and close/reopen. Capture a screen recording and
   canonical output. Record latency, frame and memory observations and compare
   them with an explicitly adopted physical-device budget before deciding a pass.
4. Review keyboard/focus, labels, errors/status announcements and essential
   coordinate/import/save/export controls with an actual supported screen reader.
   Record device/browser/assistive-technology versions and any unmet operation.
5. Put recordings and a dated result note in `resources/`. The agent will hash
   and retain the uploads, record copies and destinations, inspect the evidence,
   and update receipt and acceptance separately. A device listing alone is not
   a passing validation report.

Missing physical/assistive-technology evidence blocks the applicable full
scenario and OG13 acceptance. It does not block independent maps/domain work.
