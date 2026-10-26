# Public postal explorer

The product map workspace searches a country-qualified six-digit PIN through the
public postal API. It requests canonical geometry and explicit inline neighbour
pages pinned to the selected release. The sidebar loads 16 neighbours at a time;
only loaded rows are highlighted. Edge neighbours are teal, the selected PIN is
blue and optional corner contacts are orange with dashed outlines. Positive
shared lengths below 0.01 m are displayed as `<0.01 m`.

Search, neighbour buttons and point-candidate buttons work with a keyboard.
Click a highlighted polygon to select it, or choose **Find PIN on map** for the
point lookup. Shared-boundary ambiguity offers all returned candidates. Missing
geometry, incomplete coverage, an unknown code, complete-empty and dependency
failure have separate messages. Sources and their effective dates are available
under **Postal sources and release**. Unknown source dates remain unknown.

A new selection or corner toggle cancels the previous request and advances its
request generation. Late successes and failures cannot replace the latest
selection. Release/geometry/graph identities, page counts and duplicate IDs are
checked before highlighting; a failed continuation clears neighbour results.
Coordinate picking takes priority over postal polygon selection; starting postal point picking leaves coordinate mode. Style recreation and map retry restore canonical source data. Public requests
omit account cookies and use the configured client base path.

For configured four-service workspace integration, see
[the postal/canonical-feature contract](RELEASE-POOLS.md#postal-and-canonical-features-in-the-configured-workspace).
Its bounded same-pin and process-restart cursor proof is separate from this
standalone explorer's authored-graph fixture. Physical devices, actual-source
admission and full production acceptance remain open.

Reusable validation:

```sh
node --test tests/map/postal.test.mjs
python3 scripts/postalexplorer/probe.py --project chromium-desktop
python3 scripts/postalexplorer/probe.py
python3 scripts/postalexplorer/probe.py --base /maps-service/
```

The browser runner owns a fresh PostGIS database and actual Go handler/store.
It uses the existing P04 intake/staging setup and an explicitly authored graph
read fixture (17 edge neighbours and one corner), independently from the W02
graph-builder inventory. It reuses the product map/asset runner and the pinned
five-project browser matrix. Browser outputs include request/console logs,
screenshots, first-failure traces and exact input/build/browser hashes. The local
TLS certificate exception applies only to this disposable fixture.

`--project` or `--grep` is selective development evidence. Full root and subpath
inventories remain required for local W04 acceptance. The point ambiguity case
injects a labelled API response to test candidate controls; it does not replace
native exact point classification. Source admission, actual India samples,
physical-device touch and full OG11 scenario/production acceptance remain open.
