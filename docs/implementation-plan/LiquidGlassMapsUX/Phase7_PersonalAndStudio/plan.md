# Phase 7 — Personal and Studio

**Goal:** a signed-in user finds their own things in one place: places, routes, areas and notes. Editors get a
focused Studio mode for drawing and data tools, out of the consumer's way. Today the private panels (`RoadPanel`,
`AreaStudio`, `PrivateAreas`, `PrivateContentSearch`, `PrivateBoundaryLookup`, `SavedRoutePanel`, `Inspector`,
`RelationsPanel`, `AnalysisPanel`) are all stacked in the same sidebar as public browsing.

## Backend — saved places (approved by the user, 11 December 2026)

A new private resource, built on the same patterns as saved routes (`internal/savedroutes`): owner-scoped,
revision-checked, archived rather than hard-deleted, cleared on access change, and with a private cache identity
bound to the caller and authorisation revision (P13-T025 rules).

- `GET/POST /api/v1/places`, `GET/PUT /api/v1/places/{id}`, `POST /api/v1/places/{id}/archive|restore`.
- Record: `{id, revision, label (≤ 64 bytes), kind: home|work|starred, feature_ref?: osm:…, point:[lon,lat],
  created_at, updated_at}`. There is at most one active `home` and one active `work` per owner, enforced by a partial
  unique index. Limit: 500 per owner.
- A PostGIS migration is added by editing the existing migration set in place (global rule 7).
- The ApiGateway `MapsRoutes.java` policies for the new paths go on `codex/maps-production-integration`, following
  the area and saved-route policy classes, with a unit test and a review PR.
- `scripts/performance/load_users.py cleanup` compares its table list with the catalogue and refuses on a difference (CP-114):
  add the new table there. Find out whether any other job deletes an owner's rows, and cover the table there too.
- Grant revocation, session-change clearing and unknown-ID parity (an absent or foreign ID answers exactly like an
  unknown one) follow the acceptance-evidence lessons memory: assert every oracle.
- Contract: added to `contracts/openapi/maps-v1.json` in place.

## Client

The live national site hides the saved-route, relations and analysis panels today (`tests/e2e/serve-workspace.mjs:44-45`).
Before showing any of them there, confirm in the source why each is hidden. If a server capability is missing, keep it
hidden and say so; do not enable it by removing the condition.

### 7.1 Account menu (avatar in the search pill)

- When signed out, it shows Sign in (the existing shared `SignInSheet`, unchanged).
- When signed in, it shows the account name and a sheet section **Your places**, which has Home and Work quick
  chips, starred places, Your routes, Your areas, and Notes. Settings has theme, units (metric only for now), and
  clearing recent searches. Sign out stays.
- Home and Work appear as one-tap chips under the search pill when set: "Directions home".
- Starred places render as small star pins (`mapMarker` tone) when "Your places" is on in the layers sheet.

### 7.2 Private overlays and lookups

- "My areas" overlay toggle → layers sheet. Overlay drawing is unchanged (`PrivateAreas` map logic is moved).
- Private content search → a "Your stuff" group in the omnibox suggestions when signed in. It queries
  `/api/v1/search/resources` only after a short debounce and only while authenticated. Results are labelled
  "Private".
- Custom areas at a point → a section on the "What's here" card (phase 4), with the existing ambiguity copy kept.
- Every private section obeys `usePrivateScope` clearing exactly as today. The tab-inactive notice ("Private content
  is hidden while this tab is inactive…") becomes a glass toast with "Check access".

### 7.3 Studio mode (editors)

- Entered from the account menu ("Open Studio"), only when the session's scopes allow editing (`scopes.ts`). It is
  lazy-loaded (phase 3 split).
- Layout: the same full-bleed map. A floating **tool rail** (glass-float, vertical on desktop, horizontal bottom bar
  on phones) holds Draw area, Edit vertices, Import, Export, Road notes, Metadata, Relations and Analyses. The sheet
  shows the active tool's panel. Exiting Studio returns to the exact public view, which keeps the `publicCamera`
  restore semantics.
- terra-draw controls are restyled through its adapter options with token colours. Drawing keeps all current
  validation and limits (`areas/*`).
- Analyses and Relations stay available exactly where their scopes allow (fixture or inactive scopes), labelled as
  such.

## Out of scope

Sharing private items with other accounts, and offline maps.
