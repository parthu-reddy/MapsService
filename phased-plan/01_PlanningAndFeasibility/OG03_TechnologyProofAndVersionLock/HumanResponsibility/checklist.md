# OG03 — Human input and resource receipt checklist

The agent maintains this checklist. `[x]` means **provided**, `[ ]` means
**not provided**. Receipt is separate from test validation and acceptance.
Instructions: [human-responsibility.md](human-responsibility.md).

Last reconciled: 2026-10-19 against the user's messages and recorded evidence.
A browser-settings screenshot is present in `resources/browser-access/`. No
human-supplied physical-device test report or recording has been received. Browser automation screenshots already under
`evidence/` remain there and are not human device-test submissions.

## Requested actions and inputs

- [x] HR03-01 — Docker started by the user. The agent verified the daemon and retained actual engine/probe evidence. No Docker setup action remains.
- [x] HR03-02 — Browser access enabled and the local preview authorised. Earlier actual browser interactions worked; effective access is now usable as recorded below. No repeated permission is requested.
- [x] HR03-03 — Supported clients clarified in chat: Android, iPhone/iPad and desktop web browsers, with touch, pointer and keyboard controls. No platform choice remains.
- [ ] HR03-04 — Physical Android test device/OS/browser identification and actual operation results when its preview connection is ready. Add notes and any screenshots/recording under `resources/device-testing/android/`.
- [ ] HR03-05 — Physical iPhone/iPad device/OS/browser identification and actual operation results when its preview connection is ready. Add notes and any screenshots/recording under `resources/device-testing/ios/`.

Desktop and narrow-viewport checks are supporting agent evidence, not a
physical-device pass. These pending test environments do not block independent
implementation. No purchase, platform decision or immediate device connection
action is requested here.

## Agent processing and copy log

| Item ID | Provided source | Review/validation | Resource/copy destination |
|---|---|---|---|
| HR03-01 | User's Docker-started message | Verified in [technology review](../../../../evidence/P02/reviews/20261019T070335.708752Z/report.json) | Action; no uploaded file to copy |
| HR03-02 | User's browser-enabled message and explicit local-preview request | Actual [browser proof](../../../../evidence/P02/editor-browser-verification/20261019T070156.163504Z/report.json) | Agent evidence stays under `evidence/P02/` |
| HR03-03 | User's cross-device clarification in chat | Requirement recorded in [execution state](../../../../execution/STATE.json); physical compatibility remains open | Decision; no uploaded file to copy |
| HR03-04 | Not provided | Android physical touch unexecuted | Not assigned |
| HR03-05 | Not provided | iOS/iPadOS physical touch unexecuted | Not assigned |

For newly submitted files, add the receipt date, original upload path and
SHA-256, validation result, chosen working/evidence destination and verified
copy hash to this log. The agent may copy resources wherever implementation
needs them, retaining the upload. Record derived files separately. Check each
receipt only when the corresponding item was actually supplied; do not turn a
layout test or a stated product target into a real-device test result.

## Current browser access regression

- [x] User previously authorised/enabled browser use; no new authorisation is requested.
- [x] Current tool access usable: subsequent native IAB interactions and isolated Chromium E2E succeeded. Prior disabled-setting failures remain historical.
- [ ] New foundation UI rendered/interaction acceptance: pending agent-owned automation; browser permission is resolved.

Exact current steps and affected work are in [human-responsibility.md](human-responsibility.md).


## Current prepared previews and pending action

- [x] Agent built the separate editor lifecycle preview on 8785; 30 document/vendor tests and all static HTTP assets pass. This is agent evidence, not a supplied human resource.
- [x] Agent prepared the actual cartographic preview on 8787 and tile/font service on 8786; archive/style/glyph HTTP checks and static asset hashes pass.
- [x] Effective browser access is usable after the earlier mismatch. Native IAB controls and the independently authorised isolated Chromium E2E executed; no settings change or repeat human action was needed.
- [x] Current editor/map automated interaction and local-asset network checks validated across five projects; 58 combined passing cells and two explicit inapplicable pointer cells. Limited visual Latin/Kannada/Devanagari sample inspection is recorded; broad script coverage and physical devices are separate.
- [ ] Physical Android/iOS evidence received and inspected. No new device report or upload was supplied in this interval.

No new user resource was copied. Upstream font assets were acquired by the agent
and are separately pinned with source/bytes/licence hashes in the cartographic
experiment; they are not human upload receipts.


## Browser-setting confirmation and screenshot received

- [x] HR03-06 — User confirmed **Already enabled, still blocked** and supplied a settings screenshot. The Browser switch is visibly on; full CDP is off. This fulfils the setting-confirmation request.
- [x] Agent preserved the screenshot bytes in `resources/browser-access/` and verified the copy SHA-256.
- [x] Effective Browser tool access restored: subsequent native interactions opened 8765. The prior retry failure is retained.
- [x] New automated editor/cartographic checks executed. Full matrix and physical acceptance results are tracked separately in the owning implementation record.

| Item ID | Original upload | SHA-256 | Preserved copy and verification |
|---|---|---|---|
| HR03-06 | `/var/folders/0h/ntc9lth93bq3sgfrgr9f9ylm0000gn/T/TemporaryItems/NSIRD_screencaptureui_PN7u4X/Screenshot 2026-10-19 at 18.08.59.png` | `31637df549f3c23c4ec7432dce63bb542a59846580c58132fedfa767710b40e9` | `phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/HumanResponsibility/resources/browser-access/Screenshot 2026-10-19 at 18.08.59.png`; copy hash matches; visible enabled-setting evidence reviewed, subsequent effective browser access usable |

Current capability/evidence record: `evidence/P02/browser-access/20261019T124007.328812Z/report.json`. No credentials were requested or copied.

## Access resolution evidence

Current access record: `evidence/P02/browser-access/20261019T132105.179198Z/report.json`. The user
explicitly requested isolated automated E2E; no credentials, new permission or
full CDP are requested. The physical-device receipts above remain unchecked.

Agent-owned current browser evidence: `evidence/P02/e2e/20261019T134836.064497Z-combined/report.json`. This combines unchanged original passing cells and explicit selective reruns; no fresh full-suite pass or physical-device receipt is inferred.
