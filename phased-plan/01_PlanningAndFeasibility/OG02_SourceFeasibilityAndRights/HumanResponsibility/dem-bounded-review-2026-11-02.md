# Reviewed bounded DEM proposal — 2 November 2026

Status: technical/source review prepared; **approval pending, not activated**.
User authorised resuming source reviews; that instruction is not source admission.

Existing source: `Copernicus_DSM_COG_10_N12_00_E077_00_DEM`,41,962,096bytes,
SHA-256 `a58736cc901e3baca38721d0dd4b1048bf2a67328592e93420c7413d5012ae02`. The retained original, existing51,840,000byte
Float32 grid and conversion manifest were rehashed once; no raster was reparsed
or reconverted. Use is limited to the existing one-degree Bengaluru-region tile.
The exact machine-readable policy is `dem-bounded-review-2026-11-02.json`.

Proposed use is a local, inactive terrain/hillshade fixture and read-only DSM
surface profiles. The DSM includes buildings and vegetation. Native1arcsecond
sampling is nominal30m, with no local accuracy or surveyed/road-deck claim.
EGM2008/metres is the product declaration; the TIFF has no separate vertical
GeoKey. Public2021 is a mirror revision, not the local sensing/fill date.

NoData/fill policy: the complete existing conversion observed no nonfinite
samples and no NoData tag, with235.5–1514.2628173828125m range. Preserve finite
values, including any valid zero; do not manufacture zero heights for oceans or
missing coverage. Outside footprint or a required unknown interpolant stays
unavailable. Do not interpolate across unknown cells or extrapolate. Historical
fill/epoch/quality masks are unknown and must remain labelled unverified; absent
masks and no observedNaNs cannot establish surveyed accuracy or no past fill.
The publisher documents separate quality-mask layers; none is supplied here.

The current official GLO30 licence is hash-identical to the retained full licence:
`9cd37d37ea654bbcaf0a2e059e6a3a5b5f76072824d8dd860ccf274ada8951bd`.
It provides reuse/modification rights subject to its terms, notices and downstream
obligations. This packet does not grant provider endorsement or national/public
production authority. Full original and modified notices and disclaimer must
accompany the fixture using the retained full licence, including Article6.
Primary documents: `evidence/planning/next-nine-source/20261102T112700.692927Z/resumed/20261102T130429.659603Z/primary/receipt.json`.

## Decision needed

The operator/designated source-use reviewer should record approve/reject/needs-
evidence for this exact hash and bounded use, reviewer identity/date, the accepted
terms/notice obligations and the listed limitations. Place a non-secret decision
at `HumanResponsibility/resources/dem-source-use-decision-2026-11-02.json`, or
provide an explicit reviewed decision in chat for the agent to record verbatim.
No new dataset upload or credentials are requested. Approval here would permit
this bounded local fixture only; it would not supply independent surveyed heights,
postal/OSM admission, political-display approval or production activation.

This decision blocks actual accepted-DEM variants of P06-T017/P12-T006/P12-T032.
Other source reviews and independent implementation continue. Before a source is
mounted, preserve a current source-use fence and safe withdrawal/no-partial-output
checks. The existing synthetic fixtures are separate engineering proof.
