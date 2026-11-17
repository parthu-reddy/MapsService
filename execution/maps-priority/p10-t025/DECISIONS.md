# P10-T025 decisions

> The original grant-only checkpoint is retained below. The [combined follow-up](WITHDRAWAL.md) records the completed withdrawal variant.

## Result

The grant-revocation variant passes on the owned Java/Go composition. One
recipient warmed 17 representations of three private records shared through
the owner grant route. The 17 representations:

- **Area:** document, history, export, resource tile, overlay, and an executed
  export-job artefact.
- **Saved route:** document, revision, path inspection with its sealed cursor,
  graph-pinned saved-route roads, and the staged token.
- **Road note:** record, revision, history, section list, and section inspection.

After each owner revoke, the stored epoch rose by exactly one. The recipient's
immediate identical replays then returned non-disclosing 404s, or 200 without
the revoked record where the parent stays readable. Those replays reused the old
ETag, the old sealed cursor, the same path revision and the staged token.

- **Ungranted editor:** replaying the recipient's URLs and cursor before and after
  revoke got nothing.
- **Anonymous:** got 401.
- **Owner:** kept 200, including through the same cursor.

Every response was `private, no-store`, and no 304 came back. All 18 replay
request IDs were found in the Go edge log. See the
[variant report](revocation-variant-report.json) and the
[verification](VERIFICATION.json).

No Maps or Java product defect was observed. Each representation rechecks
current grants in its read transaction: `access.Store.authorize` reads the grant
FOR SHARE, and `PageWhere`/`PageWhereFor` filter each record. The inspection
cursor binds only the target, position and time, and its reader reauthorizes
the actor. The calculated-route inspection projects only public published road
records, so a graph or staged pin never reaches private notes.

## Open variant

The procedure step is "Revoke grant or withdraw publication; issue new requests
as prior recipient/public". The expected outcome names "revoked/withdrawn
values". Withdrawal and the public-request reads are an enumerated variant, so
P10-T025 stays open. Exercising that variant needs two things.

- **A publisher with MFA.** `internal/access/access.go` `allowed` refuses publish
  and withdraw unless the actor is an approved publisher with `mfa`.
  IdentityService `0a22ab27` returns `mfa=false` for every Maps OTP session.
  This is the authentication-strength decision already handed to the Java owner
  after PR #19.
- **A Gateway route.** ApiGateway `9dfb3140` `MapsRoutes.classify` admits no
  `POST /api/v1/road-metadata/records/{id}/(publish|withdraw)`, nor the area
  metadata equivalent. The Maps editor handler implements both actions. The Go
  edge mount in `internal/edge/routing.go` is left unchanged until the Java
  owner fixes the route contract, so no unreachable route is added.

On 17 November 2026 the user decided that both variants are required
([input decision](../../../docs/development/INPUT-DECISIONS.md)).

## Fixture scope

The Maps role rows, the seed road read grant and the parent section read grant
are SQL fixture rows, as in P11-T011. No product route admits Maps roles, and
delivery grants accept only `area`, `saved_route` and `metadata`. The measured
grants and revokes use the owner route only. The ungranted editor received the
same section read as the recipient, so only the note grant separates them.

## First failures

Two attempts failed before the passing run, and both are retained.

- **Run 1:** the leak oracle counted the granted recipient's warm tile decode,
  because its phase was `warm_decode` rather than `warm`. See
  [first-failure.json](first-failure.json).
- **Run 2:** after every revocation assertion had passed, an edge log read with
  `--tail 2000` exceeded the fixture helper's 64 KiB buffer.

Neither was a product result.
