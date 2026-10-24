# Primary references checked for this supplement

**Checked:** 19 October 2026. These references support narrow feasibility/design points; they do not establish that the proposed application is implemented, a specific dependency version is compatible, or the operator is legally cleared.

| Primary reference | Supporting point | Remaining implementation obligation |
|---|---|---|
| [PostGIS ST_CoverageSimplify](https://postgis.net/docs/ST_CoverageSimplify.html) | Coverage-aware simplification preserves common-edge consistency for valid coverage; pinned GEOS/PostGIS support matters | RS05 must test the actual pair and invalid-input fallback; canonical geometry remains separate |
| [Sigstore signature verification](https://docs.sigstore.dev/cosign/verifying/verify/) | Verification can constrain identity/issuer as well as artefact signatures | RS03 chooses actual trust policy, provenance, rotation and execution enforcement; no universal keyless/default identity is assumed |
| [Osmium tool manual](https://osmcode.org/osmium-tool/manual.html) | Bulk change application/extraction have explicit source/reference requirements | RS10 must prove snapshot/feed/checkpoint compatibility and interruption semantics |
| [Nominatim search API](https://nominatim.org/release-docs/latest/api/Search/) | The local geocoder has defined query/filter semantics | RS08 needs a measured suitable prefix index; existing full search does not prove autocomplete quality |
| [India Post DIGIPIN](https://www.indiapost.gov.in/digipin) | Digital geocoded addressing is distinct from ordinary postal addressing and supports local algorithm use | RS13 must pin official specification/code/licence/vectors and protect linked precise locations |
| [Official DST geospatial guidelines](https://geospatial.dst.gov.in/Guidelines.aspx) | Operator/data classification and political-map requirements require specific review | RS01 is a conservative placement profile; it is not blanket legal advice about every user/download/provider |
| [CERT-In directions, 28 April 2022](https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf) | The official directions include a rolling 180-day log provision for listed entities and Indian-jurisdiction storage | RS04 owner must resolve current applicability, exact log classes, enforcement and retention policy; do not retain every private payload by default |
| [MeitY DPDP Rules and enforcement-timeline collection](https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa?pageTitle=Digit) | Official rules, corrigendum and enforcement timeline are distinct resources | Current operator-specific commencement/applicability must be established; this review does not equate publication with all duties being in force |

The local [research report](../maps-deep-research-report.md) is the actual comparison source. Its opaque internal citation tokens are not reproduced as usable evidence. Its missing sandbox ZIP and external contract files were not available and have not been independently read.
