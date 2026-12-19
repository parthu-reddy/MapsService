# Phase 2 validation

`tests/deploy/test_proxy_admission.py` is a unittest module that parses the Caddyfiles with a small block tokenizer
(braces and lines), not regex over the whole file.

1. **Order:** both Caddyfiles have a global `order maps_admission before reverse_proxy`.
2. **Classes:** inside the `@gateway` handle there are exactly two `maps_admission` blocks, named `tiles` and `api`.
   Their codes are `PROXY_TILE_BUSY` and `PROXY_API_BUSY`.
3. **Coverage:** for a generated set of gateway paths, each path matches exactly one class's matcher.
   - The set covers `/api/v1/…`, `/terrain/…`, and `/public/<64hex>/…` and `/assets/<64hex>/…` (tile, style and
     pmtiles).
   - Non-gateway paths match neither class.
4. **Bounds:** the 1x peaks are re-derived from response rows with the interval sweep used for README.md.
   - The rows are those of P14-T005 `20261215T104510Z` (rated) and P14-T006 `20261218T045916Z` (steps 0–1).
   - Each must satisfy `active >= 1.6 * peak`.
   - `(active + queued) / capacity_tiles_per_s + wait < 1.0 s`, with the capacity taken from the rerun's hold window.
   - If the evidence is absent locally, the test uses the recorded values and says so in its output. It never skips
     silently.
5. **Guards seen failing:** each of 1–4 has been seen failing on a planted defect (missing order, one class removed,
   active 32), and those runs are recorded in the checklist.
6. **Container:** `caddy validate --config <rendered>` in the Phase 1 image exits 0, and its exit status is checked.
