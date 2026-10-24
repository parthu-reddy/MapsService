# Bounded public search release adapter

`internal/releasesearch` connects the existing release-specific discovery Store
and fixed native Nominatim context to a `releasepool.Backend`. Product services
do not mount it. The existing native candidate format requires tiny synthetic
sources; this is not source admission or India/production acceptance.

The trusted host supplies a complete `releases.Manifest`, two canonical
`releases.Artifact` descriptor byte strings, a release-specific discovery Store
and a `discovery.Native` with an explicit expected index release. Both
descriptors keep the existing mandatory exact `search_source` and `coverage`
dependencies. The admitted host remains responsible for those dependency
artifacts and their compatibility review. Adapter construction changes no
registry, admission, publication, database row or active pointer.

| Component | Exact descriptor payload |
| --- | --- |
| `search` | `json.Marshal` of the verified `searchindex.Manifest`; it pins the complete sealed index dump and source/config inventory |
| `poi` | `json.Marshal` of `Store.Binding(ctx)`, including release/source/index identity and the exact public read-model fingerprint |

The binding hashes length-prefixed canonical release JSON, complete coverage
EWKB, and every feature row in C-collated feature-ID order. PostgreSQL JSONB
serializes names, address and POI flags; feature geometry uses complete EWKB
instead of a geometry-to-JSON cast's display precision.
The bounded fingerprint refuses more than 1,000 rows or more than 1 MiB of
feature-row bytes. It also bounds coverage bytes. These are tiny engineering
limits; a production-size offline sealing format and version compatibility are
separate work. Reconstruct bindings using the same pinned database/native
versions; revalidate when those versions change.

```go
adapter, err := releasesearch.New(ctx, releasesearch.Config{
    Manifest: manifest, Descriptors: descriptors,
    Store: releaseSpecificDiscoveryStore,
    Native: discovery.Native{Root: sealedIndexRoot, Expected: expectedIndexRelease},
})
if err != nil { return err }
backends["search"] = adapter.Backend() // supply verified graph and tile backends
if err := manager.Warm(ctx, adapter.Release(), backends); err != nil {
    adapter.Backend().Close()
    return err
}
handler, err := manager.Handler("/maps-service/")
```

Serve through the manager so current admission, review generation, session
window, credentials, cancellation and draining remain enforced. The internal
backend callback alone does not confer admission. Supported public paths are
`{base}v1/sets/{release}/search/search`, `/reverse`, `/features/{typed-id}` and
`/pois`, with the existing discovery query grammar. GET/HEAD are supported;
POST and other paths are refused. Responses are no-store. Native query URLs,
protected content, postal dispatch and coordinate-to-postal dispatch are not
added. Existing discovery validation owns query/language/cursor semantics.

Construction verifies the native dump/source/config and actual native marker,
version and forward/reverse canaries, plus the exact database read model. Each
operation checks the database binding before and after buffering the existing
public handler's bounded response. Every successful result additionally requires
a complete current native probe before projection; forward/reverse keep their
existing native probe before querying. Validation errors retain the owning
handler's status without an additional native probe. A stale/corrupt native context, changed read model,
closed instance or cancelled context yields unavailable; it never adopts a
different index/read release. There is no public geocoder fallback.

Use one adapter instance per warmed set. `Backend()` copies component maps.
Close is idempotent and permanently fences that instance; it deletes nothing.
The host owns the database pool, root, native process and any reference counting,
retaining them until pool retirement/draining completes. Each native process
uses the existing fixed loopback HTTP and Unix-socket database namespace. Hosts
serving different native indexes must provide isolated native namespaces and
their trusted transport composition. This slice does not build that distributed
host or claim simultaneous distinct-index serving.

Run the reusable scoped proof:

```sh
python3 scripts/releasesearch/probe.py
```

For a later adapter-test/runner-only change, `--reuse-regressions <passed
report.json>` reuses the four ordinary package results only after exact full
dependency-map, command and retained-artifact verification. Changed runtime
sources are refused. Native adapter/recovery checks always run fresh, and reuse
is labelled with zero extra ordinary test executions.

The runner verifies a retained tiny sealed index and its source/builder
provenance, restores it into one network-disabled digest-pinned Nominatim
container, and creates two actual PostGIS read models with different supported
coverage. Root/subpath release switches retain old forward/reverse/detail/POI
results; new clients see the new coverage. Descriptor/dependency/native/DB faults,
inclusive fingerprint row/byte budgets, public path/query restrictions, cursor
crossing, close/cancellation and revocation are checked. An independent binary
invocation after actual database and process restart compares exact bindings
and result bytes. Ordinary affected race methods, vet and integration compile
run separately; commands, source/fixture hashes, failures and owned cleanup are
retained under `evidence/P13/search-adapter-runs/`.

Registry, graph and tile adapters in this search fixture are explicitly
synthetic. It does not replace their native/SQL proofs. Full original scenarios,
browser/product mounting, simultaneous distinct native indexes, distributed
retention/reconstruction, real sources/India/operator/physical-device and
production acceptance remain open. Canonical phase proofs and shared next-action
trackers are not replaced by this independent adapter record.
