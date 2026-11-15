# Seven-procedure delivery after Maps PR #17

The frozen baseline is 420/507 scoped passes, 81/168 delivery passes and
87 open. The original procedures and dependency edges are frozen by
[CURRENT-BATCH.json](../../CURRENT-BATCH.json). The exact outcomes matter
independently of component CI.

## Backend changes

- The Java-connected Go edge keeps its bounded upload deadline for requests
  with bodies. It leaves the HTTP/1 read deadline alone on bodyless requests,
  where the earlier deadline could interrupt the disconnect watcher and
  cancel a current-identity check on a reused connection.
- The owner grant/revoke route uses the existing least-privilege stores for
  areas, saved routes, and road metadata. The current Java guard, Origin and
  CSRF checks, approved owner, exact resource revision and idempotency key
  govern each permission change. Its authorization epoch and audit event
  commit with the grant. Domain checks continue to apply to dependent notes.
- ApiGateway forwards only the three registered protected POST types to Go,
  under both registered Maps URI forms. The commit went to the existing
  [Java review branch](https://github.com/parthu-reddy/ApiGateway/pull/3)
  with [commit-level review and evidence](https://github.com/parthu-reddy/ApiGateway/pull/3#issuecomment-6888084519).
  The test binaries use IdentityService
  `0a22ab27a711cd6df4b1fa7e1709ec7e67603829` and ApiGateway
  `9dfb3140952d08893da7100883bad6ed4e998861`.
- Selecting an authorized private area opens a MapLibre popup using literal
  text. Reauthorization updates that label and removes the popup immediately
  when the selected area is cleared or disappears from the permitted view.

## Scenario evidence

| Procedure | Observed outcome |
| --- | --- |
| P05-T016 | The documented shared authorization fixture used pinned Keycloak and least-privilege PostGIS, a real MFA publisher, both editors, viewer, separately revoked user, anonymous client, and scoped machine credential. Two public and five hidden records were interleaved with one granted record in a common bounding geometry. Editor B returned the exact same three ordered records through terminal list and search pages. Conditional requests, strict response shape, cursor binding/tampering, and reuse after revoke exercise the private boundary. |
| P11-T011 | Composed Java/Go/Chromium acceptance wrote an area, saved a native route and annotation with the product UI, and created a road note on a real saved section. It tested names, custom fields and IDs across three domains and every original actor. Owned parent grants were fixture setup; each tested grant and revoke used the normal owner route. Cross-domain continuation returned exactly three records and reached a terminal response. |
| P15-T016 | Real expired/revoked Java credentials and the owned Identity outage exercised current protected reads, writes and login while existing rendered public tiles remained usable. After resume, repeated protected reads, a freshly signed-in editor's persisted write and failed stale replays met the original criteria. |
| XC-T001 | Both separately serving edges and Gateways warmed the exact MVT, document, and export URLs. Both denied the same conditional requests from revoked and ungranted editors, and the owner remained authorized. The same browser document lost the popup and overlay in 3,703 ms against the 8,000 ms bound. This run observed 994 private pixels before revoke and zero after. The independent public renderer still rendered the expected roads and POIs. |
| P13-T012 | The native G1/G2 test held real route and match responses in flight, served fresh G2 traffic and observed the drain and retention gate. The protected PostGIS metadata handler first authorized the viewer. After an owner revoke advanced the authorization epoch from 2 to 3, the same viewer got 404 under both live contexts, while the owner retained access. |
| XC-T022 | The browser rendered hostile strings literally in the popup, saved-route panel and private search. It read the queued export and independent overlay, checked persisted values and denied unauthorized projections. Three unsafe typed URLs were refused. The controlled ingress observed only its positive control and the Valhalla loopback observer saw only registered route options. |
| XC-T021 | The legacy scoped worker regression and current Java person path have separate authority. The composed Java stack needs a deployed worker contract which validates the originating user's current authority, followed by both grant-loss timings, independent persisted audit and result ID/list/download proofs. |

The fixture and safety decisions follow CP-006, CP-018, CP-037 and CP-045.
The Canonical Maps production readiness and launch gates retain their own scope.
