# ADR 0005 — Initial workload and admission budgets

**Status:** adopted engineering defaults; capacity is unmeasured and unrated.

Start with a tiny local fixture tier. The small-pilot experiment is 20 dynamic
requests/s, 200 logical tile requests/s and 25 concurrent interactive sessions.
The source 500-RPS smoke mixture remains 425 tiles, 50 postal reads, 20 routes
and 5 writes/s. Neither implies national capacity. The dynamic mixture is
30% postal, 25% routes, 20% search/geocode/POI, 15% area/metadata reads,
5% authenticated writes and 5% bounded spatial/advanced work.

The versioned workload contract retains original 10/50/5/100-ms stretch values
separately from engineering targets. Every target names its boundary, payload,
cache state, workload, machine inventory and client location. The later user deployment target is4CPUcores/24GBRAM/200GBdisk; the earlier
8-vCPU/32-GiB/500-GiB hypothesis is historical. Neither is measured capacity.
Exact observed hardware, admitted corpus and costs require P02/P14 measurements
and operator budget.
Medium/scale tiers are not launch promises. Cold-cache numerical acceptance
remains a P02 decision that must be resolved before P14 rating; cold failures
must be retained and reported.

Browser lab defaults are 10-Mbps down/2-Mbps up, 80-ms RTT and 4× CPU slowdown.
Record actual browser/GPU/device versions and test a physical mid-tier Android
device and desktop before client acceptance. Availability, RPO and RTO are
objectives requiring funded architecture and real restore/incident evidence.

Initial inclusive maxima are 10,000,000 compressed and uncompressed area bytes,
25,000 vertices, 100 parts, 100 holes, 65,536 metadata-record bytes, 64 top-level
attribute keys and 8 nested containers below the attributes root. Additional
metadata bounds are 16,384 UTF-8 bytes per string/key and 1,024 array items.
Each object/array increments container depth; scalars do not. Test L−1/L/L+1.

Reject byte excess with 413 PAYLOAD_TOO_LARGE; parsed complexity excess with
422 TOO_COMPLEX; malformed input with 400; unsafe JSON numeric values with
422 UNSAFE_NUMBER. Preserve null/false/zero/Unicode and reject duplicate keys.
No truncation is permitted. Compressed bytes must be bounded before decoding
and decoded bytes during streaming. Cancellation must stop downstream work.
The actual HTTP/decompression/SQL/engine implementations remain later phases.

Check permitted source metadata daily and initially build weekly candidates,
subject to actual source availability and measured capacity. Display source,
acquisition, build and activation dates separately. Missing source dates remain
visible unknowns. Source cadence is not a promise of fresh official data.
