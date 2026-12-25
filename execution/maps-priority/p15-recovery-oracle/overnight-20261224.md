# Recovery, certificate and telemetry checks: night of 23–24 December 2026

Branch `claude/recovery-drills-466f27`; on `main` since 24 December. The session that owns the ledger decides the ledger changes; this file
only reports. Receipts are under `evidence/P15/` in the worktree of this branch. Git ignores that folder, so the results
are written out here. "Isolated" means an owned copy of the server stack on the Mac
(`scripts/recovery/isolated_stack.py`), not the live site.

## Result

| Procedure | Result | What is missing |
|---|---|---|
| XC-T020 | Recorded as passed on 24 December. The isolated drill passes with the rules of 24 December, 10:35 IST | Nothing |
| P15-T011 | **Every step passed at fixture size**: useful service back 217 s after the declared loss (limit 14400 s) | The time to bring back the real map data, search and routing files. Fixtures cannot show it |
| P15-T031 | Open. The isolated drill passes, step 5 included | Control withdrawal needs a product route, or the user's decision to leave it out of scope. The live run needs the user's yes and their approval key |
| P15-T008 | No private data in any log or metric, isolated or live | The user has not adopted a retention policy, which is the precondition |
| P15-T020 | Redirects, ranges, cookies, proxy path, bad certificates and internal renewal passed | The expiry alert (R8), a bad origin certificate behind Cloudflare (R9), and the two live findings below |
| P15-T030 | The restore with the newest edits passed as a rehearsal | It must run last, after the other core procedures close |

## Defect found and fixed

**A restored database signed people back in.** A dump holds every browser session and worker credential of its moment.
The drill first failed with `the owner session from before the loss still works` (20261223T224419Z). The restore step of
the live procedure now ends them before any service starts, and fails if one is left. The same drill then passed.
This is a change to an operator tool (`scripts/recovery/staging_restore.py`), so it needs no ship.

Also changed:

- `edge_drill.py` found no fixed asset, because the page's settings had changed shape. It reads the current shape again.
- The staging recorder no longer needs a 15-minute wait for old sessions. It requires the proof that they were ended.
- `probe.py` serves its saved graph with the current pinned engine. The image it named is no longer on the Mac.

## The isolated stack

Compose file, edge, database, journal, Java sign-in and gateway are the product's. Two edge replicas run behind the
gateway. People, areas and road notes were made through the product's own API; the basemap and the road graph are small
synthetic fixtures. Limits:

- The proxy and sign-in cache images are the pins of 21 December, because the current ones are not on the Mac and
  nothing may be downloaded.
- The gateway is the current ApiGateway commit's classes over the published image of 21 December.
- India place search and the national data are not in it.

## XC-T020

Runs: `fence` 20261223T231307Z and `rebuild` 20261223T235309Z; `probe.py` 20261223T225806Z for point-in-time recovery.

| Original assertion | Observed |
|---|---|
| Protected reads and writes, and publication and control serving, before reconciliation | 14 protected paths, asked plainly and with their old validators, answered 503 `RECOVERY_SECURITY_FENCED` with no mark, on both kinds of request. A grant, a publish, an export run and directions were refused too. The map, its style, a tile and the capabilities answered 200 |
| No restored stale grant or withdrawal opens anything | The restored database held the revoked grant and both withdrawn notes as published. After the journal was applied: the revoked person gets 404; both notes are gone from the public answer and the route; an export queued or finished before the loss gives nothing |
| Unknown history keeps it closed | With the journal removed every scope stayed closed, cause `journal_coverage` |
| Sessions and credentials | All three old sessions are signed out; no old worker credential is live; new sign-ins see the current state |
| Public, editor, revoked and saved-road-note journeys | Passed after reopening and again in normal mode, with a new area, note, publish and withdraw |
| Loss and recovery time against the adopted limits | `fence`: 1.4 s of loss, 50 s to useful service. `rebuild`: 14.7 s and 217 s. Limits: 3900 s and 14400 s. The loss time is how long the drill waited, not what a schedule would give |

**On the server the loss limit is not met today**: the hourly backup is off (`config/deploy/backup.json`) and has no
storage place. That is the user's open decision R2.

## P15-T011

`rebuild` removed every container, volume, network and setting of the stack, then rebuilt it from copies: settings, keys
and certificates, Maps database, sign-in database, journal, road graph and basemap. Seconds after the declared loss:

| Point | Seconds |
|---|---:|
| Everything removed | 16.9 |
| Settings, keys and map data back | 32.0 |
| Both databases back | 62.7 |
| Start without the journal key refused | 117.9 |
| Start without the sign-in service refused | 139.0 |
| Private features open | 211.1 |
| All journeys pass | 216.7 |

These include three deliberate failures, each of which stopped the recovery by name:

| Missing | What happened | Next action it names |
|---|---|---|
| Security journal key | The edge refused to start, `invalid_recovery_configuration` | Put the key back from the operator's secret store |
| Database copy missing or damaged | `missing_backup` and `checksum`, before anything was replaced | Take the newest earlier copy that verifies |
| Sign-in service | Sign-in answered 503 `AUTHORITY_UNAVAILABLE` | Restore its database and signing key, then start it |

Not shown: DNS, a new server, and the transfer of the national data. For the original scope on a real server the
decisions R3 (which clean environment) and R10 (sign-in data) are still needed (R2, where backups live, was settled on 25 December); the steps are
in [Phase 4](Phase4_EnvironmentRestore/plan.md). No command is ready for it: the teardown step is not written, and it
must not be before R3 is decided.

## P15-T031

Everything in the XC-T020 table, and:

- The lost updates by event, the restore point, the copy's and journal's checksums, and separate times for data loss,
  database restore (4.6 s) and reconciliation (2.3 to 3.9 s after the start request, 8 scopes on two edges) are in the receipt.
- A second reconciliation added no event. Each lost change exists once.
- Routing control: `probe.py` restored a real point in time that lacks a control withdrawal. With history, two separate
  instances and two routes show it withdrawn. Without history it stays closed. The product mounts no routing-control
  decisions yet, so this uses the domain code with fixed people, not sign-in.

R5 (a publisher and a control on staging) blocks only a run on the live server.

**The live run**, only on the user's yes. It replaces the staging database with a copy taken a minute earlier. Private
features stop for about 8 minutes (rehearsal 2 took 10:23 to 10:31 UTC); the public map stays up; everybody signs in
again. No load run may be active. The commands are in
[Phase 3](Phase3_SecurityRestore/plan.md), without the former 15-minute wait. Step 5 adds a second restore of the same copy and the
time the user needs to decide, so private features stop for longer than those 8 minutes.

### Step 5, finished on 24 December

The user decided R4: only the user may approve. The edge accepts an approval file only when it is signed by the approver's SSH key, is
at most a day old and lists every open grant, publication and approved account of this exact database. What is not kept is closed
through its own domain. The rules that hold (guide: `docs/development/RECOVERY-SECURITY-FENCE.md`, "When the security history is lost"):

- An approval opens the reviewed database only. Later work counts only when it was done after its own scope had been reopened.
- What the journal holds is applied again on every start, with an approval too.
- The journal's register holds the last position of every edge's file. A file or a register that does not match is lost history, whatever
  started since. Every state against every kind of start is in the guide's table and in one table test.
- A copy of the journal that may lack acknowledged changes comes back closed: an hourly one, an older one, one used before, any copy on a new
  host. Only the last copy taken aside with the edges stopped, with nothing recorded since, is the whole history.
- The cost of a change follows the number of files, not of changes. A change gives up on the journal's lock at its deadline.
- An edge that cannot read its register starts with the protected scopes closed.
- An approval names one state of the journal. It ends with the next loss of history or the next approval.
- A later approval stands in for all history before it.

- **Database cases:** `make controls-test` run 20261224T045043Z passed, 12 of 12, with `ASignedApprovalStandsInForLostHistory`.
- **Drill `fence`,** run 20261224T045330Z, passed at its first attempt on two edges:
  - Without the journal, 14 protected paths, plain and conditional, stayed closed for 14.4 s (24 refusals, all `journal_coverage`).
  - With the journal put back as the whole history, all 8 scopes opened 0.9 s after the start request. Useful service was back 38.9 s after
    the incident. A second start added no event.
  - The same database copy was restored again, the file with the changes was removed and the same two containers restarted: closed.
  - The plan listed 5 open items and 7 accounts, all set to close. A signed list with one account missing opened nothing
    (`approval_incomplete`) and changed no ledger. The full list closed 3 items (the viewer's grant and both notes) and kept 2. All 8
    scopes opened by `reapproval`, 3.1 s after the start request. Two edges closed each item once.
  - Old sessions were dead. After new sign-ins the viewer got 404, the kept grant worked, both notes were gone from the public
    answers, and an export waiting since before the loss was refused. A restart without the approval opened by `history`.
- **Drill `rebuild`,** run 20261224T050026Z: the hourly backup was taken by the product's own code before a revoke and two withdrawals, then everything was
  removed. The rebuilt stack held that backup only (`whole=no`): closed for 16.2 s (24 refusals, all `journal_coverage`). The approval
  closed the 3 items and kept 6, all 8 scopes opened, and all journeys passed 150.4 s after the loss.
- The drills ran on the files of the commit that adds this text, before they were committed; the receipts name the commit before.
- **Planted faults:** 86 of 86 caught for the approval and the journal (`p15_reapproval.json`). Of the 33 in the older specification only the
  one whose text changed was run again, and was caught.

## P15-T031 and XC-T020 by original assertion

"Shown" means observed on the isolated stack with synthetic records. The owner of the ledger has not accepted these rows; "Shown" is
this folder's own reading, and the review decides.

| P15-T031 assertion | Result | Evidence and limit |
|---|---|---|
| A restore within the loss limit is not proof; nothing stale opens before reconciliation | Shown | Variant B; `rebuild` with an hourly backup from before the changes |
| Public immutable map keeps serving, without private content | Shown | Map, style, tile and capabilities answered 200 while 14 protected paths and directions were refused |
| Variant A applies lost changes once and in order, on all instances, caches and queued jobs | Shown, controls in part | `fence` for grants, notes and jobs on two edges. Control withdrawal only in `probe.py`, with the domain code and fixed people. The product mounts no control decisions, so this part needs a product route or the user's scope decision |
| Old sessions and credentials end; sign-in alone revives nothing | Shown | Ended by both restores; checked after the approval and after Variant A. IdentityService's own session list is not touched |
| Only verified scopes reopen; a repeat changes nothing | Shown | Second reconciliation and the restart after the approval added no event |
| Variant B needs explicit approval with current authority; what is unresolved stays closed | Shown | The approval steps above. The signer was a throwaway key, not the user. An item that is not kept is revoked or withdrawn; a scope that is not fully listed stays closed |
| Evidence of lost updates, restore point, checksums, scope timing, probes; separate times | Shown | Receipt 20261224T045330Z: loss 1.7 s, database restore 4.4 s, reconciliation 0.9 s, useful service 38.9 s, approval 29.8 s |

| XC-T020 assertion | Result | Evidence and limit |
|---|---|---|
| No stale grant or withdrawal opens anything; unknown history needs ended credentials and approval; public map independent | Shown | As above, now including the approval branch |
| Public, editor, revoked and saved-road-note journeys after the restore | Shown | After Variant A, after the approval and in normal mode |
| Measured loss and recovery time meet the adopted limits, or fail explicitly | Shown for the drill | `fence` 1.7 s and 38.9 s, `rebuild` 5.8 s and 150.4 s, against 3900 s and 14400 s. On the server the loss limit is not met today (hourly backup off, R2) |

## P15-T008

- Isolated (`logs` 20261223T225120Z): signed-in people made areas, addresses, notes, exports, searches and routes, sent
  broken requests, and used a wrong code and a worker token. All was repeated with the Maps database stopped and with the
  sign-in database stopped. The logs of 14 containers, IdentityService and gateway included, hold none of the planted
  values (marks, address, coordinates, phones, cookies, CSRF values, worker token, publisher password) and nothing of ten
  general classes. The same search found every planted value in a control container. Metric labels are few and fixed on
  both edges, spatial and routing.
- Live, read only (23 December, 19:36 and 19:38 UTC, before the load run): 13 services clean before and after anonymous
  requests with planted values.
- Not covered: IdentityService's logs on the Food Delivery server (that server may not be used; the same commit was searched
  here).

Missing: adopt or edit [the draft policy](../../../docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md). Its rows marked
**gap** (a log store with automatic expiry, 72-hour diagnostic captures) then have to be built.

## P15-T020

- Live, read only (20261223T193834Z): HTTPS redirect, eight open-redirect probes, conditional and range requests, cookies,
  and the addresses in the page's settings gave no finding. Two others did:
  1. The public certificate for `labouffe.in` ends on **6 January 2027** and had not been renewed on 23 December. Cloudflare
     renews it. **Look at it in the Cloudflare dashboard** (SSL/TLS, Edge Certificates).
     **25 December:** the dashboard shows a new certificate, active, and a backup, both to 5 February 2027. At 02:14 UTC the site still
     served the old one on both host names, for ECDSA and RSA. Look again on 30 December.
  2. Cloudflare adds its own analytics script (`static.cloudflareinsights.com`) to the page for some visitors. It is not in
     our source. Turn off Web Analytics for the site in Cloudflare, or accept it.
- Isolated proxy with the live proxy file (`local_tls_drill.py`): expired, foreign and wrong-name certificates are refused by
  a strict client, each for its own reason. Plain HTTP only ever redirects to HTTPS. A renewed certificate is served with
  its new serial.
- Isolated internal certificates (`certificates` 20261223T230207Z): with an expired edge or database certificate, protected
  requests got 502 and nothing fell back to an unencrypted connection. `internal_ca.sh` then issued four new certificates from the same
  authority, a second call issued none, and the journeys passed.

Missing: R8 (alert) and R9. For R9 the origin certificate on the server is swapped for a wrong one for about 5 minutes and
the whole site is down in that time. Steps: [Phase 5](Phase5_EdgeTLS/plan.md), step 3. The eight-hour load run owns the server until about
12:50 IST on 24 December. After it is collected, repeat the read-only check:

```bash
python3 scripts/deploy/edge_drill.py $(date -u +%Y%m%dT%H%M%SZ)
```

## P15-T030

`rebuild` had an edit made after the last publication, and a revoke, two withdrawals and a sign-out after the backup. All
were current after the recovery. The precondition (every other core procedure closed) is not met, so this is a rehearsal.
When it is met:

```bash
python3 scripts/recovery/isolated_drill.py rebuild
```

## Missing evidence for the four not worked on

Read from their original texts and human-task files. Nothing was run for them.

| Procedure | Missing |
|---|---|
| P15-T001 | It is the final audit of every requirement and feature. It needs the results of all the others, a stored run and a reviewer for each row, and both planned files (`manifest.json`, `final-requirement-feature-audit.json`) |
| P15-T023 | The user's adoption of `docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md`, recorded as `publication-moderation-policy-decision.json`. Then a run of publish, correct, report, withdraw, retention, deletion and dispute under the adopted rules, backups included |
| P15-T025 | A person's screen-reader pass (OG25 `HumanResponsibility/screen-reader-checklist.md`, marked not done), and the browser workflows with weak network on the current release |
| P15-T026 | A named operator who did not write the recovery scripts, doing the restore from the runbook with a realistic incident. The isolated stack above can be the place for it |

## Runs, failures included

| Run (UTC) | Result |
|---|---|
| fence 224347Z | failed: macOS `wc` pads its number, so the live script's guard refused. Drill fixed |
| fence 224419Z | **failed on purpose**, with the new restore step left out: old session still works |
| fence 224505Z | passed |
| rebuild 224614Z | failed: the drill did not remove the map containers. Drill fixed |
| rebuild 225150Z | passed |
| logs 225004Z, 225045Z | logs clean; the metrics request itself failed. Drill fixed |
| logs 225120Z | passed |
| certificates 230005Z | failed: an edge that cannot start has no address to ask. Drill fixed |
| certificates 230207Z | passed |
| rebuild 230402Z, fence 230813Z | failed: the first sign-in after IdentityService started took 1.4 s and the edge gave up (503). The next try worked. The drill now tries again and reports it |
| rebuild 230845Z | passed, but its missing-sign-in check was refused for a missing form token, so it proved nothing. Check fixed |
| fence 231150Z | failed at the last journey: the per-person write limit (429). The drill now waits as told and reports it |
| fence 231307Z | passed with the final tool |
| rebuild 231506Z | failed: directions passed the edge's time limit (`upstream_deadline`, 2.8 s) with the Mac at load 58 from other work. The corrected missing-sign-in check passed in it |
| rebuild 235309Z | passed with the final tool, at load 25; sign-ins tried again: 0 |
| probe 225120Z, 225354Z | failed: a saved input, then an old engine image, not on the Mac |
| probe 225500Z, 225521Z | failed: `preexisting_resource_changed`, other containers changed beside it; in 225500Z the tool was also edited while it ran (`input_drift`) |
| probe 225806Z | passed |
| controls-test 20261224T030415Z | passed, 12 of 12 |
| fence 20261224T030717Z | passed, with the approval, at its first attempt; load 3, 58% memory free |
| controls-test 20261224T033559Z | failed as intended: new cases run without their rules |
| controls-test 20261224T034456Z | passed, 12 of 12, with the rules |
| fence 20261224T035042Z | passed, with the rules, at its first attempt; 64% memory free |
| controls-test 20261224T040249Z | failed as intended: a new case run without its rule |
| controls-test 20261224T041123Z | passed, 12 of 12, with the positions in the register |
| fence 20261224T041408Z | passed, with the restart after a lost file, at its first attempt; 62% memory free |
| controls-test 20261224T042427Z | failed as intended: a new case run without its rule |
| controls-test 20261224T045043Z | passed, 12 of 12 |
| fence 20261224T045330Z | passed at its first attempt; 63% memory free |
| rebuild 20261224T045525Z | failed: macOS `tar` added its `._` files to the drill's copy of the journal, and the edge refused them. Drill fixed |
| rebuild, second start | stopped before it touched anything: a folder of the failed run was in the way. Drill fixed; no receipt |
| rebuild 20261224T050026Z | passed |
| planted defects | 34 of 34 caught (`mutate.py tests/deploy/mutations/p15_recovery.json`) |

One product behaviour to know: soon after IdentityService starts, a sign-in can fail with 503 and work on the next try. It was
seen on this Mac, which was under load for part of the night; it was not measured on the server.

## Receipt checksums (SHA-256)

| Receipt under `evidence/P15/` | SHA-256 |
|---|---|
| `isolated-recovery/20261223T231307Z-fence/receipt.json` | `6fc046320333f26cc0ce22b551755827af919d33cec9ae1f160ba0bbf5c019a8` |
| `isolated-recovery/20261224T030717Z-fence/receipt.json` | `358fa5acf934afee095620fe85c3c3768779b4468f4184d0abf7af4a0e1a0725` |
| `isolated-recovery/20261224T045330Z-fence/receipt.json` | `887165764928da5a3bc0ddad454cf79d5f63b6e1a90df34b2030093358dfc8ee` |
| `isolated-recovery/20261224T050026Z-rebuild/receipt.json` | `0b055c5c7864e51be3739ec997b5132142e185b083997780090c55ab3f709007` |
| `isolated-recovery/20261224T045525Z-rebuild/receipt.json` (failed) | `0a1049985d43e6b4bb0982fd1db7f79d635ad16796a3e6db59464bba85c7f3af` |
| `../P05/controls-runs/20261224T045043.369935Z/report.json` | `16c7244f094472719692a018e99210b6e4976e12ad64a4d6a7dcc0bc4b13d1e6` |
| `isolated-recovery/20261224T041408Z-fence/receipt.json` | `7961f0139c52fdfd81e81439a85ff3c88d5e2a6eac701cbf99a701519a763ae1` |
| `../P05/controls-runs/20261224T041123.193605Z/report.json` | `195b19b7fd218b6425e6d0424535ddb5bdfaef5d0d816a4859d616922a4c7ff1` |
| `isolated-recovery/20261224T035042Z-fence/receipt.json` | `f03f872f07a207dab8bfc2cc760366e258a5822e25d16ea545877975101e9306` |
| `../P05/controls-runs/20261224T034456.738796Z/report.json` | `f7cb23d0105577ffd9a585ce3ec9d08983b91faa0f5b17bebf0218b071dc292a` |
| `../P05/controls-runs/20261224T030415.689046Z/report.json` | `de5fb4d1eea7e36307b472bad0fee183678578ddc7c58b65dbedd2b763cbe439` |
| `isolated-recovery/20261223T235309Z-rebuild/receipt.json` | `fdf5fb3e08429a6d2060b72e6db6e9dcc3f96b97668f8bd3cbf1428afd7b9c9a` |
| `isolated-recovery/20261223T225120Z-logs/receipt.json` | `bc4034d1c5f4db4ce5d5a87dcde3daa38da116145eb5bc57b7c52db9e6aab585` |
| `isolated-recovery/20261223T230207Z-certificates/receipt.json` | `3d0f7460edada85be1972dfe292557e93f5613f29caa0d823665ee917a3e6f73` |
| `backup-runs/20261223T225806Z/report.json` | `8687962e8a08457aee5f3748a008db50167f53b92104e8eb0df46709a388076e` |
| `P15-T020/local-tls-drill.json` | `b5f5db2857de5cda3e733862e501c2ffe0c5535da8fc88292c800298e9efb858` |
