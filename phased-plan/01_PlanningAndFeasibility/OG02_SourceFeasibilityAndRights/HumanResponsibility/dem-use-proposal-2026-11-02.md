# Bounded Bengaluru terrain-use proposal — 2 November 2026

Status: prepared for review; **not admitted and not activated**. This packet uses the existing sample and retained feasibility evidence. It requests no duplicate upload, purchase, country-wide import or political-coverage work. It supplies no independent height measurements or source-use approval.

## Exact proposed input and use

Use only `Copernicus_DSM_COG_10_N12_00_E077_00_DEM`, GLO30 Public2021 mirror product, acquired on28October2026. Original41,962,096bytes, SHA-256 `a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02`. The original remains at `evidence/acceptance/session/20261027T205003.194144Z/continuations/20261028T121553.451160Z/terrain-source-candidate/original.tif`. The agent rehashed it on2November without parsing or copying it again; receipt: `evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/bounded-dem-use-proposal/receipt.json`.

The next proposed use is an **inactive local engineering terrain preview** over this one tile: visual hillshade and read-only surface-height inspection, labelled as a DSM that includes buildings and vegetation. Do not use it to determine road-deck heights, bridge clearance, surveyed ground elevation, routing legality, safety, construction or a production accuracy claim. Any approved test use must be separately labelled from actual-source production admission. An approval for this packet cannot authorise national coverage, externally distributed products or production activation.

## Declared technical limits

The retained review observes3600×3600Float32COG samples, WGS84 PixelIsPoint, north-first sample centres from77°E to77.9997222222°E and12.0002777778°N to13°N, at1arcsecond spacing. Approximately30m grid spacing and0.1m encoding increments do not establish positional or vertical accuracy. Product documentation declares EGM2008/metres; this TIFF provides no independent vertical GeoKey. The product is a surface model; local acquisition epoch, historical fill and local fill epoch remain unknown. General2011–2015 capture dates and the Public2021 product revision must not be substituted for those unknowns.

No NoData tag or nonfinite samples were observed. That does not prove no values were historically filled, or make zero an ocean/no-data value. Until a reviewed no-data/quality policy covers this exact tile and intended use, terrain capability stays unavailable. Outside the actual footprint, and for void or unsupported-reference calculations, preserve the existing typed unavailable response; do not fill, extrapolate or substitute a coloured theme.

The retained conversion processed all12,960,000samples, and262,144output pixels have engineering evidence. Agreement with a conversion oracle does not establish independent surveyed accuracy. P12-T006/P12-T032 still require their own applicable admitted-source/reference-height assertions; this packet does not supply them. The actual-terrain variants of P06-T017/P12-T002 also retain their protected/Java and other original preconditions.

## Terms review to bind before any admitted use

The retained1November review, rather than this proposal, is the source of the conditional licence findings: `evidence/acceptance/dem-feasibility/20261101T131144.668711Z/dem-feasibility-review.json`. Its captured full licence is `current-primary/licence.pdf`, SHA-256 `9cd37d37ea654bbcaf0a2e059e6a3a5b5f76072824d8dd860ccf274ada8951bd`; publisher/mirror URLs, retrieval times and hashes are in `current-primary/receipt.json`.

The reviewer must bind the exact source/mirror/product and the proposed local use to the captured full terms, and record the required original/modified source notice, liability wording and downstream obligations from that licence. Do not infer endorsement or branding permission from free availability. This document is not a grant of rights, a substitute licence or a claim that those obligations have been accepted. If the supplied terms do not cover the exact source/use, record refusal and the missing evidence rather than approving a generic dataset name.

## Resource and implementation bounds

Reuse the existing engineering conversion only after its recorded hash and transform version are checked; do not create another parser or derivative merely for this proposal. Original+existing float32 grid total93,802,096bytes. Retained conversion measurements are4.622seconds and122,798,080bytes peakRSS, against a256MiB/90second conversion budget. These are measured local conversion figures, not a hosting tariff, national storage/egress estimate or funded high-availability capacity.

Any next integration must remain opt-in and inactive, confined to this tile, with the existing HTTP/pixel/no-data/out-of-coverage and metadata gates. Prepare source/admission and attribution changes for review before activation. Do not modify Java, acquire more DEM data, publish a release or change the production-ready flag under this proposal.

## Required review outputs and what they block

1. Agent technical follow-up: supply a defensible exact-tile no-data/fill/epoch/quality policy, preserving every unknown, plus the independent reference evidence required by the particular original terrain procedure. A missing reference is an unfinished assertion, not a failed upload.
2. Maps Data Approver or the designated source-use reviewer: record accept/reject/needs-evidence for this exact SHA-256 and bounded local use, reviewer identity/role/date, the evidence reviewed, permitted scope, complete obligations/notice text, explicit limitations and remaining gates. Receipt and technical checks alone cannot provide this decision.
3. Store the non-secret decision as `HumanResponsibility/resources/dem-source-use-decision-2026-11-02.json` (or a clearly dated successor), and retain any supporting issuer documents. Do not put credentials or tokens in the decision. A decision may reject the proposal; no approval is inferred from silence.

Those outputs block admission of this proposed actual tile/use and the dependent actual-terrain variants. They do not block independent synthetic Maps work, the current P13-T011 isolation procedure, or reuse of already supplied OSM/postal receipts. No immediate blanket approval or new resource upload is requested in this chat.
