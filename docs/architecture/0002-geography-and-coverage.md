# ADR 0002 — Exact postal relations and explicit coverage

**Status:** adopted engineering semantics, P00; actual data and engine gates open.

Canonical geometry is EPSG:4326 with longitude then latitude. Web Mercator
derivatives support display. Postal identity includes country and postal-code
text; geometry and adjacency additionally pin the canonical boundary release.

Two distinct valid postal entities are direct neighbours only when their
interiors do not intersect and their common boundary has a positive lineal
length. Test positivity before display rounding; no minimum business-length
threshold is allowed. Corner contact is separate. Every positive gap remains
outside default adjacency; a distance of at most 3 metres is diagnostic only.
Classify identical, contained and overlapping interiors before shared edges.
Never compute canonical relationships from simplified tiles or silently repair
source geometry. Ambiguity or numerical instability enters a reviewed finding.

Political display boundary, supported coverage, completeness and network
reachability are separate facts. Coverage uses covers semantics, includes its
boundary and excludes holes. Shared postal boundaries return all matches with
explicit ambiguity. Entire custom areas and unsimplified result paths must be
covered; inside endpoints do not prove the connecting path is covered. Do not
silently clip canonical geometry. Source/political/ferry/water policy still
requires admitted source evidence and an explicit product profile.

P00 fixtures have exact synthetic rectangle coordinates in planar metres and
declared predicates. They review the classification decision. PostGIS validity,
DE-9IM, geodesic lengths, complex holes/multipart topology and real India-source
quality remain the P02/P04/P07 acceptance work, not a claim of these fixtures.
