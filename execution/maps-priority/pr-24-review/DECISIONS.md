# PR #24 backend and acceptance review

The review compared submitted Maps head `1e998dc4` with main `64e3c611`.
The exact Java integration heads are IdentityService `c649c7e2` and ApiGateway
`a0078c563`. Both matched their remote integration branches and the pinned
owned fixture images. The shared approved MFA publisher and scoped worker
exercise the same composition as the procedure actors.

| Procedures | Backend review |
| --- | --- |
| P05-T023 | The edit and revoke take the same exclusive resource row lock. Grant reads occur under that lock and revision, event, receipt and outbox effects commit together. The saved-area HTTP mutation now checks that its edit grant is accompanied by private read authority. |
| P05-T031 | Both GET and replay use `GetSavedView` for response authorization. Replay first checks its receipt under the mutation lock, then independently checks the current grant and epoch under a shared resource lock before materializing the response. A completed receipt cannot authorize the response. The PostgreSQL barrier holds the replay in materialization while revoke waits. The native HTTP gate controls both the authorization check and header emission for read and replay. |
| P05-T024 | The Go relay resolves current Java authority on each domain request, checks the still-current relay, and bounds the resulting principal. Java reads the active-user flag and current session. Protected calls refuse disabled accounts while public assets are served independently. |
| P05-T029 and P08-T036 | Session polling is passive. Relay idle and absolute expiry gate protected requests, and fresh authenticated mutations require exact Origin and CSRF proof. The original browser flow exercises the real five-minute idle expiry. An expired write through the actual API receives 401 with no row created. |
| P05-T030 | Go verifies the Gateway's mTLS certificate, rejects forwarded identity headers and reserves bearer handling for the explicit worker route. The owned ingress probe covers private services, engine discovery, catalogue and operator surfaces. Authenticated queries using SQL or query parameters receive 400. |
| P08-T026 | Archive requires the current revision, appends a retained revision and preserves authorized history. Current lists, overlays and point discovery require an active, validated head. |
| P08-T032 and P08-T033 | The saved snapshot and overlay read the current authorized revision from PostgreSQL. Overlay pages check each grant again after acquiring resource locks and send private, no-store responses. The renderer clears invalidated projections and fences stale work. The delayed-response journey checks a rendered positive control, revocation, zero private DOM/pixels, and subsequent server refusal. |

Before the Go fix an edit-only grantee could receive 404 after committing an
edit because the document-returning HTTP method also requires private read
authority. The product transport now checks private read and edit before
effects or receipt replay inside the existing lock. Publication visibility
alone cannot satisfy private read. This check preserves distinct grants for
other consumers and leaves old idempotency command bytes valid. The current
post-commit authorized response read remains necessary for a revoke that
commits between the operation and its acknowledgement.

The additional browser fixes apply the same account check when joining a
sign-in completed in another tab. Studio draft discard now clears coordinate
fields and pending drawing work and releases temporary export URLs. The
focused regression fails on the submitted TypeScript source.

The submitted verification referenced two missing concluding browser reports.
They were recovered from the submitting clone and matched both published
SHA-256 digests. The reviewed receipts supersede the submitted active references
and preserve their historical bytes.

The rebuilt Go stack at `31a7fb5` passed 14 Chromium tests covering all nine
originals and six earlier shared-actor procedures. The native PostgreSQL suite
passed the GET and replay first-byte gates, edit-only 404 without revision or
audit changes, saved-area lifecycle and restart recovery. The affected Go
unit checks, 72 web unit tests, both TypeScript checks and the contract check
passed. The live fixture cleanup recorded zero owned containers, networks and
volumes. The ledger retains 453/507 scoped and 114/168 delivery passes with
54 open. The fixture uses synthetic inputs and desktop Chromium. Production
readiness remains false.
[Verification](VERIFICATION.json) · [Acceptance finish](finish.json)
