"""Map-data release preparation shared by the local stack (scripts/dev/local_identity_stack.py) and the deployment
(scripts/deploy/stack.py). Promoted from the execution harnesses `p15-t005-derivatives/harness/stack.py`
(prepare_public) and `release-admin/harness/stack.py`; those files stay byte-identical because receipts pin them.

The release a web build embeds is a pure function of the asset bundle manifest bytes, the public TileJSON URL and the
origin, so the local stack and the deployment compute it in one place. Two things are admitted, the same two the Go services (internal/mapsource) admit:
an owned synthetic fixture (`synthetic: true`, `production_admitted: false`, no source), and a build of the OSM India
extract the user admitted as H6 on 3 December 2026 (`synthetic: false`, `production_admitted: true`, `source_sha256`
equal to `H6_ADMITTED_SOURCES`). Anything else is refused. See
docs/deployment/OracleStagingDeployment/Phase9_MapDataProfile/HumanResponsibility.
"""
import hashlib
import json
import shutil
from pathlib import Path

SNAPSHOT = 'public-maps/snapshot/manifest.json'
BUNDLE = 'map-assets/bundle/manifest.json'
# H6, 3 Dec 2026 (docs/development/INPUT-DECISIONS.md): the OSM India basemap may be served publicly from this host.
# Source SHA-256s only: india-261018.osm.pbf. Coverage, political and DEM data are not admitted.
H6_ADMITTED_SOURCES = frozenset({'ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06'})
# Phase 12, 3 Dec 2026 ("Real, all of India"): the Kaggle All India Pincode Boundary source may be served from this host
# (PIN lookup, neighbours, point lookup). Source SHA-256 only; the office-directory CSV (701ee84b...) stays unadmitted.
POSTAL_ADMITTED_SOURCES = frozenset({'fda259ea5e9a44ad992080f9edb9b21d81e4dc64d27a1812436943d956661947'})

# 28 Dec 2026: OpenStreetMap's water polygons, the sea of the basemap (docs/development/INPUT-DECISIONS.md).
WATER_ADMITTED_SOURCES = frozenset({'eca8a62c73d7022c134af56447f851bc6115fddb4b37d97febca3753dd98f9a1'})

# 23 Dec 2026 ("merge this to our search"): Overture Maps places for India, release 2026-12-16, the file the user
# downloaded. Served only through the type-ahead index built from it; every supplier is credited in the notice.
OVERTURE_ADMITTED_SOURCES = frozenset({'f943576886599c4ec37a5c73e16aaf0a852a029f407b3b8881538980680c0bd1'})


class AdmissionRefused(ValueError):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def is_real(value):
    """True for a manifest of the H6-admitted real source, False for a synthetic fixture. Exactly one of the two shapes
    is admitted: every other combination of the three fields is refused (the Go services apply the same rule)."""
    if not isinstance(value, dict):
        raise AdmissionRefused('manifest is not an object')
    synthetic, admitted, source = value.get('synthetic'), value.get('production_admitted'), value.get('source_sha256')
    if synthetic is True and admitted is False and source is None:
        return False
    if synthetic is False and admitted is True and isinstance(source, str) and source in H6_ADMITTED_SOURCES:
        return True
    raise AdmissionRefused('only synthetic fixtures or the H6-admitted OSM India source may be served')


def admit(raw, label):
    """Refuse a data manifest unless it is an owned synthetic fixture or names the H6-admitted source hash."""
    try:
        value = json.loads(raw)
    except ValueError:
        raise AdmissionRefused(f'{label}: manifest is not JSON') from None
    try:
        is_real(value)
    except AdmissionRefused as refusal:
        raise AdmissionRefused(f'{label}: {refusal}') from None
    return value


def tile_url(origin, snapshot_manifest):
    return f'{origin}/public/{sha256(snapshot_manifest)}/basemap.json'


def release(origin, snapshot_manifest, bundle_manifest):
    """The asset release revision maps-assets serves, as the web build embeds it (VITE_PUBLIC_MAP_RELEASE)."""
    revision = sha256(bundle_manifest + ('\n' + tile_url(origin, snapshot_manifest) + '\n' + origin + '/').encode())
    return revision, f'{origin}/assets/{revision}/release.json'


def check_prepared(runtime, origin):
    """Validate a prepared runtime directory exactly as the web build needs it; returns the release URL or None."""
    snapshot, bundle = Path(runtime)/SNAPSHOT, Path(runtime)/BUNDLE
    if not snapshot.exists() and not bundle.exists():
        return None
    if not snapshot.is_file() or not bundle.is_file():
        raise AdmissionRefused('complete prepared public fixtures required')
    snapshot_raw, bundle_raw = snapshot.read_bytes(), bundle.read_bytes()
    admit(snapshot_raw, 'snapshot')
    admit(bundle_raw, 'bundle')
    public = json.loads((Path(runtime)/'public-maps/public.json').read_text())
    assets = json.loads((Path(runtime)/'map-assets/assets.json').read_text())
    if public.get('public_url') != origin + '/' or assets.get('public_url') != origin + '/' \
            or assets.get('tilejson') != tile_url(origin, snapshot_raw):
        raise AdmissionRefused('prepared public fixture origin differs')
    return release(origin, snapshot_raw, bundle_raw)[1]


def prepare(source, runtime, origin):
    """Copy the snapshot and bundle from `source` (a directory holding public-maps/ and map-assets/) into `runtime`,
    bound to `origin`. Admission is checked on the source bytes before anything is copied, so a refused fixture never
    reaches the runtime directory or the server. Returns dict(snapshot_sha256, release, release_url, tile_url)."""
    source, runtime = Path(source), Path(runtime)
    snapshot_raw = (source/SNAPSHOT).read_bytes()
    bundle_raw = (source/BUNDLE).read_bytes()
    admit(snapshot_raw, 'snapshot')
    admit(bundle_raw, 'bundle')
    for name, directory in (('public-maps', 'snapshot'), ('map-assets', 'bundle')):
        for path in sorted((source/name/directory).rglob('*')):
            if path.is_symlink():
                raise AdmissionRefused(f'{name}: symbolic links are refused')
        target = runtime/name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(source/name/directory, target/directory)
    tile = tile_url(origin, snapshot_raw)
    documents = {
        'public-maps/public.json': dict(directory='/data/snapshot', public_url=origin + '/', martin_url='http://martin:3000',
                                        live_fixtures=False),
        'map-assets/assets.json': dict(directory='/data/bundle', public_url=origin + '/', tilejson=tile),
    }
    for relative, value in documents.items():
        (runtime/relative).write_text(json.dumps(value, indent=2) + '\n')
    revision, url = release(origin, snapshot_raw, bundle_raw)
    return dict(snapshot_sha256=sha256(snapshot_raw), release=revision, release_url=url, tile_url=tile)


def tree_digest(*directories):
    """One SHA-256 over relative path and content of every file, for reuse decisions keyed on exact inputs."""
    digest = hashlib.sha256()
    for directory in directories:
        directory = Path(directory)
        for path in sorted(p for p in directory.rglob('*') if p.is_file()):
            digest.update(f'{directory.name}/{path.relative_to(directory)}\0'.encode())
            digest.update(sha256(path.read_bytes()).encode())
    return digest.hexdigest()
