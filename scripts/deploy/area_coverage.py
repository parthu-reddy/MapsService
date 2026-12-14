#!/usr/bin/env python3
"""Product coverage for signed-in areas on the staging VM (P14-T005 Phase 1).

    python3 scripts/deploy/area_coverage.py build   # cells from the retained national postal build, on the VM
    python3 scripts/deploy/area_coverage.py load    # one transaction into the staging database, as the owner role
    python3 scripts/deploy/area_coverage.py check   # loaded cells equal the manifest; the PIN sample is covered
    python3 scripts/deploy/area_coverage.py selftest  # the same build SQL forced to split a tiny fixture deeply

Coverage is the exact union of the admitted PIN boundaries (config/deploy/national-services.json `postal`, already on
the VM; nothing is downloaded). The union is computed with a 1e-9 degree fixed-precision overlay (every source vertex has
at most 6 decimals, so no source vertex moves) and cut into a quadtree of cells under a 64 degree root: a cell is split
in four while it is larger than 1 degree or has more than 10,000 points (the spatial.postal_coverage CHECK). Every cut
uses the same fixed precision, so neighbouring cells share exactly the same seam vertices. Nothing is simplified.

`build` runs in a throwaway, network-less container of the pinned PostGIS image (deploy/pins/postgis.env, the image the
staging database runs) and proves in that container that the union of the cells equals the union of the boundaries
(symmetric difference empty). It writes the cells under /opt/maps/data/area-coverage/<build>/, keeps a copy in
.tools/national/area-coverage/<build>/ and writes the tracked manifest config/deploy/area-coverage.json, which names the
release the edge's areas config uses (stack.py passes it to vault_secrets.sh).

`load` inserts spatial.postal_releases (source_kind 'admitted'), spatial.postal_sources (role 'coverage') and
spatial.postal_coverage (purpose 'product_supported') as maps_migrator, the owner of the spatial schema, in one
transaction. Loading the same manifest again changes nothing; a release with other cells is refused.

`check` compares the loaded release, cell count and ordered cell hashes with the manifest, and requires every point of
national_services_check.py's 36-PIN sample (an interior point of each PIN polygon) to be covered by a loaded cell.
Nothing secret is printed: psql runs over the database container's local socket and no DSN is used.
"""
import argparse
import base64
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_services  # noqa: E402
import national_services_check  # noqa: E402
import pins  # noqa: E402
import remote  # noqa: E402

NATIONAL = ROOT/'config/deploy/national-services.json'
MANIFEST = ROOT/'config/deploy/area-coverage.json'
LOCAL = ROOT/'.tools/national/area-coverage'
EVIDENCE = ROOT/'evidence/deploy/area-coverage'
SERVER = '/opt/maps/data/area-coverage'
SCRATCH = '/opt/maps/scratch'
SERVER_SOURCE = f'{national_services.DATA}/postal/boundaries.geojson'
SOURCE_ID = 'kaggle:all-india-pincode-boundary-19312:v1'

ROOT_X, ROOT_Y, ROOT_SIZE = 64.0, 0.0, 64.0  # 64-128 E, 0-64 N holds every PIN boundary (checked in build)
MIN_LEVEL = 6         # 64 / 2**6 = 1 degree: no cell is larger
MAX_LEVEL = 16        # about 0.001 degree: deeper means the input is not what this was measured on
MAX_POINTS = 10000    # spatial.postal_coverage CHECK(ST_NPoints(canonical) <= 10000)
MAX_CELLS = 4096      # areas.CoverageCells
GRID = '1e-9'

# Runs on the VM host with `python3 -I`: GeoJSON features -> "postal_code<TAB>geometry JSON" lines for COPY.
CONVERT = r'''
import json, sys
features = json.load(open(sys.argv[1], 'rb'))['features']
out = sys.stdout
for f in features:
    code = f['properties']['Pincode']
    g = json.dumps(f['geometry'], separators=(',', ':'))
    if not code.isdigit() or any(c in g for c in '\t\n\\'):
        sys.exit('unexpected feature text')
    out.write(code + '\t' + g + '\n')
'''


def cell_box_sql(level, ix, iy):
    """SQL for the box of quadtree cell (level, ix, iy). Exact: every edge is a dyadic fraction of the root."""
    return (f'public.ST_MakeEnvelope({ROOT_X}+({ix})*({ROOT_SIZE}/2^({level})),{ROOT_Y}+({iy})*({ROOT_SIZE}/2^({level})),'
            f'{ROOT_X}+(({ix})+1)*({ROOT_SIZE}/2^({level})),{ROOT_Y}+(({iy})+1)*({ROOT_SIZE}/2^({level})),4326)')


def build_sql(max_points=MAX_POINTS, min_level=MIN_LEVEL):
    """The whole build, run by psql in the throwaway container. Prints key=value lines; writes /work/cells.tsv.
    selftest lowers max_points and min_level to force deep splits of a tiny fixture through the same SQL."""
    if not (isinstance(max_points, int) and isinstance(min_level, int) and 4 <= max_points <= MAX_POINTS and 0 <= min_level <= MAX_LEVEL):
        raise ValueError('build limits')
    child = cell_box_sql('l+1', 'w.ix*2+q.dx', 'w.iy*2+q.dy')
    return f"""\\set ON_ERROR_STOP 1
SET client_min_messages = warning;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE src(code text NOT NULL, gj text NOT NULL);
\\copy src FROM '/work/features.tsv'
CREATE TABLE g AS SELECT code, public.ST_SetSRID(public.ST_GeomFromGeoJSON(gj),4326) geom FROM src;
SELECT 'source_features='||count(*) FROM g;
SELECT 'source_points='||sum(public.ST_NPoints(geom)) FROM g;
SELECT 'source_invalid='||count(*) FILTER (WHERE NOT public.ST_IsValid(geom)) FROM g;
SELECT 'source_in_root='||bool_and(public.ST_Within(geom,{cell_box_sql(0, 0, 0)})) FROM g;
CREATE TABLE u AS SELECT public.ST_Union(geom,{GRID}) geom FROM g;
SELECT 'union_points='||public.ST_NPoints(geom)||' union_polygons='||public.ST_NumGeometries(geom)||' union_valid='||public.ST_IsValid(geom) FROM u;
CREATE TABLE work(lvl int, ix bigint, iy bigint, geom public.geometry);
CREATE TABLE cells(lvl int, ix bigint, iy bigint, geom public.geometry);
INSERT INTO work SELECT 0,0,0,public.ST_CollectionExtract(public.ST_Intersection(geom,{cell_box_sql(0, 0, 0)},{GRID}),3) FROM u;
DO $$
DECLARE l int;
BEGIN
  FOR l IN 0..{MAX_LEVEL} LOOP
    DELETE FROM work WHERE lvl=l AND public.ST_IsEmpty(geom);
    INSERT INTO cells SELECT lvl,ix,iy,geom FROM work WHERE lvl=l AND l>={min_level} AND public.ST_NPoints(geom)<={max_points};
    INSERT INTO work SELECT l+1,w.ix*2+q.dx,w.iy*2+q.dy,public.ST_CollectionExtract(public.ST_Intersection(w.geom,{child},{GRID}),3)
      FROM work w CROSS JOIN (VALUES (0,0),(1,0),(0,1),(1,1)) q(dx,dy)
      WHERE w.lvl=l AND (l<{min_level} OR public.ST_NPoints(w.geom)>{max_points}) AND public.ST_Intersects(w.geom,{child});
    DELETE FROM work WHERE lvl=l;
  END LOOP;
  DELETE FROM work WHERE public.ST_IsEmpty(geom);
  IF EXISTS (SELECT FROM work) THEN RAISE EXCEPTION 'cells_unsplit_at_max_level'; END IF;
END $$;
CREATE TABLE out AS SELECT format('z%s/%s/%s',lvl,ix,iy) id,public.ST_Multi(geom) geom FROM cells;
SELECT 'max_level='||max(lvl)||' min_level='||min(lvl) FROM cells;
SELECT 'cells='||count(*)||' cell_points='||sum(public.ST_NPoints(geom))||' max_cell_points='||max(public.ST_NPoints(geom))||' cells_valid='||bool_and(public.ST_IsValid(geom) AND NOT public.ST_IsEmpty(geom))||' cells_polygonal='||bool_and(public.GeometryType(geom)='MULTIPOLYGON') FROM out;
SELECT 'union_equal='||public.ST_IsEmpty(public.ST_SymDifference(c.geom,u.geom,{GRID}))||' symdiff_area='||public.ST_Area(public.ST_SymDifference(c.geom,u.geom,{GRID})) FROM (SELECT public.ST_Union(geom,{GRID}) geom FROM out) c, u;
SELECT 'cells_overlap_area='||coalesce(sum(public.ST_Area(public.ST_Intersection(a.geom,b.geom,{GRID}))),0) FROM out a JOIN out b ON a.id<b.id AND a.geom && b.geom AND public.ST_Intersects(a.geom,b.geom);
SELECT 'postgis='||public.PostGIS_Lib_Version()||' geos='||public.PostGIS_GEOS_Version();
\\copy (SELECT id,public.ST_NPoints(geom),public.ST_XMin(geom),public.ST_YMin(geom),public.ST_XMax(geom),public.ST_YMax(geom),encode(sha256(public.ST_AsEWKB(geom,'NDR')),'hex'),encode(public.ST_AsEWKB(geom,'NDR'),'hex') FROM out ORDER BY id) TO '/work/cells.tsv'
"""


BUILD_SCRIPT = r"""set -u
rid='__RID__'; work='__WORK__'; image='__IMAGE__'; source='__SOURCE__'; pin='__PIN__'; out='__OUT__'
db="area-coverage-$rid"
cleanup() { docker rm -f "$db" >/dev/null 2>&1; rm -rf "$work"; }
trap cleanup EXIT
[ "$(sha256sum "$source" | cut -c1-64)" = "$pin" ] || { echo build=source_mismatch; exit 0; }
echo '__CONVERT_B64__' | base64 -d > "$work/convert.py"
python3 -I "$work/convert.py" "$source" > "$work/features.tsv" || { echo build=convert_failed; exit 0; }
chmod 0755 "$work"; chmod 0644 "$work"/*
docker run -d --name "$db" --label mapsservice.area-coverage="$rid" --network none --cpus 2 --memory 8g --shm-size 1g \
  -e POSTGRES_HOST_AUTH_METHOD=trust -v "$work:/work" "$image" -c max_parallel_workers_per_gather=0 -c work_mem=512MB >/dev/null \
  || { echo build=database_failed; exit 0; }
ready=no
for i in $(seq 1 120); do
  docker exec "$db" psql -X -At -U postgres -c 'SELECT 1' >/dev/null 2>&1 && { ready=yes; break; }
  sleep 1
done
[ "$ready" = yes ] || { echo build=database_not_ready; exit 0; }
sleep 3
docker exec "$db" psql -X -At -U postgres -c 'SELECT 1' >/dev/null 2>&1 || { echo build=database_not_ready; exit 0; }
started=$(date +%s)
docker exec -i "$db" psql -X -q -At -U postgres -d postgres -f /work/build.sql > "$work/report.txt" 2> "$work/errors.txt" \
  || { echo build=sql_failed; head -c 2000 "$work/errors.txt"; exit 0; }
echo "seconds=$(( $(date +%s) - started ))"
cat "$work/report.txt"
install -d -m 0755 "$out"
install -m 0644 "$work/cells.tsv" "$out/cells.tsv"
echo "cells_sha256=$(sha256sum "$out/cells.tsv" | cut -c1-64) cells_bytes=$(stat -c %s "$out/cells.tsv")"
echo build=done
"""


def report_values(text):
    """key=value tokens from the build or check output (later keys win)."""
    values = {}
    for line in text.splitlines():
        for token in line.split():
            if '=' in token:
                key, value = token.split('=', 1)
                values[key] = value
    return values


def parse_cells(text):
    """cells.tsv -> [{id, points, bbox, sha256, ewkb_hex}], validated: ordered unique IDs, hashes of the bytes, bounds."""
    rows = []
    for line in text.splitlines():
        cell_id, points, x0, y0, x1, y1, digest, ewkb = line.split('\t')
        if hashlib.sha256(bytes.fromhex(ewkb)).hexdigest() != digest:
            raise ValueError(f'cell {cell_id}: hash differs from its bytes')
        bbox = [float(v) for v in (x0, y0, x1, y1)]
        if not (int(points) <= MAX_POINTS and ROOT_X <= bbox[0] <= bbox[2] <= ROOT_X + ROOT_SIZE
                and ROOT_Y <= bbox[1] <= bbox[3] <= ROOT_Y + ROOT_SIZE):
            raise ValueError(f'cell {cell_id}: outside the schema or root bounds')
        rows.append(dict(id=cell_id, points=int(points), bbox=bbox, sha256=digest, ewkb_hex=ewkb))
    ids = [row['id'] for row in rows]
    if ids != sorted(set(ids)) or not 1 <= len(rows) <= MAX_CELLS:
        raise ValueError('cells are not ordered, unique and within the cell bound')
    return rows


def cells_list_sha256(rows):
    """The ordered (id, sha256) list the database check recomputes: sha256 of 'id sha\\n' lines."""
    return hashlib.sha256(''.join(f"{row['id']} {row['sha256']}\n" for row in rows).encode()).hexdigest()


def release_id(cells_sha256):
    """A stable UUID for the coverage release, from the hash of its cells file (version nibble 5, RFC 4122 variant)."""
    h = list(cells_sha256[:32])
    h[12] = '5'
    h[16] = '89ab'[int(h[16], 16) % 4]
    h = ''.join(h)
    return f'{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}'


def manifest(rows, report, cells_sha256, build, image, source_sha256):
    """The tracked manifest. Refuses a build whose proof did not hold."""
    proofs = dict(source_in_root=report.get('source_in_root') == 'true', union_valid=report.get('union_valid') == 'true',
                  cells_valid=report.get('cells_valid') == 'true', cells_polygonal=report.get('cells_polygonal') == 'true',
                  union_equal=report.get('union_equal') == 'true', no_overlap=float(report.get('cells_overlap_area', 'nan')) == 0,
                  cell_count=int(report.get('cells', -1)) == len(rows))
    if not all(proofs.values()):
        raise ValueError('build proof failed: ' + ', '.join(k for k, v in proofs.items() if not v))
    return dict(
        description='Product coverage for signed-in areas: the exact union of the admitted PIN boundaries, cut into '
                    'cells. Written by scripts/deploy/area_coverage.py build; loaded by load; checked by check.',
        build=build, release_id=release_id(cells_sha256), source_kind='admitted', source_id=SOURCE_ID,
        source_sha256=source_sha256, server_cells=f'{SERVER}/{build}/cells.tsv', cells_sha256=cells_sha256,
        cells=len(rows), cell_points=sum(row['points'] for row in rows), max_cell_points=max(row['points'] for row in rows),
        cells_list_sha256=cells_list_sha256(rows), grid_degrees=float(GRID),
        quadtree=dict(root=[ROOT_X, ROOT_Y, ROOT_SIZE], min_level=MIN_LEVEL, max_level=MAX_LEVEL, max_points=MAX_POINTS),
        image=image, source=dict(features=int(report['source_features']), points=int(report['source_points']),
                                 invalid=int(report['source_invalid'])),
        union=dict(points=int(report['union_points']), polygons=int(report['union_polygons'])),
        proofs=proofs, build_seconds=int(report.get('seconds', 0)), versions=dict(postgis=report.get('postgis'),
                                                                                    geos=report.get('geos')))


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


def receipt(kind, payload):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    path = EVIDENCE/f'{stamp()}-{kind}.json'
    path.write_text(json.dumps(payload, indent=2) + '\n')
    return path.relative_to(ROOT)


def run_build(target, run, source, pin, max_points=MAX_POINTS, min_level=MIN_LEVEL, out=None, upload=None):
    """Run BUILD_SCRIPT on the VM; returns (output, report values). upload: bytes sent as the source first."""
    found, failures = pins.load()
    if failures:
        raise SystemExit('; '.join(failures))
    image = pins.reference('postgis', found['postgis'])
    work = f'{SCRATCH}/area-coverage-{run}'
    remote.send_bytes(target, f'{work}/build.sql', build_sql(max_points, min_level).encode())
    if upload is not None:
        remote.send_bytes(target, source, upload)
    script = (BUILD_SCRIPT.replace('__RID__', run).replace('__WORK__', work).replace('__IMAGE__', image)
              .replace('__SOURCE__', source).replace('__PIN__', pin).replace('__OUT__', out or f'{work}/out')
              .replace('__CONVERT_B64__', base64.b64encode(CONVERT.encode()).decode()))
    output = remote.run(target, script, 'area_coverage', 'build', timeout=7200, root=True)
    return output, report_values(output), image


def build(target):
    national = json.loads(NATIONAL.read_text())['postal']
    run = stamp()
    out = f'{SERVER}/{run}'
    output, report, image = run_build(target, run, SERVER_SOURCE, national['source_sha256'], out=out)
    if report.get('build') != 'done':
        path = receipt('build-failed', dict(build=run, output=output[-4000:]))
        raise SystemExit(f'build failed ({report.get("build")}); receipt {path}')
    data = remote.read_bytes(target, f'{out}/cells.tsv')
    cells_sha = hashlib.sha256(data).hexdigest()
    if cells_sha != report['cells_sha256']:
        raise SystemExit('fetched cells differ from the VM copy')
    rows = parse_cells(data.decode())
    document = manifest(rows, report, cells_sha, run, image, national['source_sha256'])
    local = LOCAL/run
    local.mkdir(parents=True)
    (local/'cells.tsv').write_bytes(data)
    (local/'report.txt').write_text(output)
    MANIFEST.write_text(json.dumps(document, indent=2) + '\n')
    path = receipt('build', dict(manifest=document, output=output))
    return dict(build=run, cells=len(rows), release_id=document['release_id'], receipt=str(path))


def fixture_geojson():
    """Selftest source: two PINs sharing an edge, a jagged coast and an island, about 60 points in all."""
    coast = [[76.0, 12.0], [78.0, 12.0], [78.0, 12.9]] + [[78.0 - i * 0.1, 12.9 + (0.07 if i % 2 else 0.0)] for i in range(1, 20)] + [[76.0, 12.9], [76.0, 12.0]]
    features = [
        dict(type='Feature', properties=dict(Pincode='560001'), geometry=dict(type='Polygon', coordinates=[[[76.0, 11.0], [77.0, 11.0], [77.0, 12.0], [76.0, 12.0], [76.0, 11.0]]])),
        dict(type='Feature', properties=dict(Pincode='560002'), geometry=dict(type='Polygon', coordinates=[[[77.0, 11.0], [78.0, 11.0], [78.0, 12.0], [77.0, 12.0], [77.0, 11.0]]])),
        dict(type='Feature', properties=dict(Pincode='560003'), geometry=dict(type='Polygon', coordinates=[coast])),
        dict(type='Feature', properties=dict(Pincode='560004'), geometry=dict(type='MultiPolygon', coordinates=[[[[79.1, 11.1], [79.3, 11.1], [79.3, 11.3], [79.1, 11.1]]]])),
    ]
    return json.dumps(dict(type='FeatureCollection', features=features)).encode()


def selftest(target):
    """The build SQL on the fixture with 8 points per cell and a 2 degree minimum, on the pinned image: deep splits must
    still give cells whose union equals the source union exactly, without overlap. Returns named results."""
    run = stamp() + '-selftest'
    data = fixture_geojson()
    source = f'{SCRATCH}/area-coverage-{run}/source.geojson'
    output, report, _ = run_build(target, run, source, hashlib.sha256(data).hexdigest(), max_points=8, min_level=5, upload=data)
    results = dict(built=report.get('build') == 'done', union_equal=report.get('union_equal') == 'true',
                   no_overlap=report.get('cells_overlap_area') in ('0',), cells_valid=report.get('cells_valid') == 'true',
                   cells_polygonal=report.get('cells_polygonal') == 'true',
                   split_below_minimum=int(report.get('max_level', 0)) > 5,
                   points_bounded=report.get('max_cell_points', 'x').isdigit() and int(report['max_cell_points']) <= 8)
    return results, report, output


LOAD_SCRIPT = r"""set -euo pipefail
cells='__CELLS__'
[ "$(sha256sum "$cells" | cut -c1-64)" = '__CELLS_SHA__' ] || { echo load=cells_mismatch; exit 0; }
C="__COMPOSE__"
existing=$($C exec -T database psql -X -At -U maps_bootstrap -d maps -c "SELECT count(*) FROM spatial.postal_releases WHERE id='__RELEASE__'")
if [ "$existing" != 0 ]; then echo load=present; exit 0; fi
{ cat <<'SQL'
\set ON_ERROR_STOP 1
BEGIN;
CREATE TEMP TABLE area_cells(id text NOT NULL, ewkb text NOT NULL) ON COMMIT DROP;
COPY area_cells FROM STDIN;
SQL
cut -f1,8 "$cells"
printf '\\.\n'
cat <<'SQL'
GRANT SELECT ON pg_temp.area_cells TO maps_migrator;
SET LOCAL ROLE maps_migrator;
INSERT INTO spatial.postal_releases VALUES('__RELEASE__','IN','admitted','__RELEASE__','__RELEASE__','__RELEASE__',false,false);
INSERT INTO spatial.postal_sources(release_id,role,source_id,source_sha256) VALUES('__RELEASE__','coverage','__SOURCE_ID__','__SOURCE_SHA__');
INSERT INTO spatial.postal_coverage SELECT '__RELEASE__',id,'product_supported',public.ST_GeomFromEWKB(decode(ewkb,'hex')) FROM area_cells;
SELECT 'inserted='||count(*) FROM spatial.postal_coverage WHERE release_id='__RELEASE__';
COMMIT;
SQL
} | $C exec -T database psql -X -q -At -U maps_bootstrap -d maps
echo load=done
"""

CHECK_SQL = r"""SELECT 'release='||count(*)||' kind='||coalesce(max(source_kind),'none')||' coverage_release='||coalesce(max(coverage_release_id::text),'none') FROM spatial.postal_releases WHERE id='__RELEASE__';
SELECT 'source='||count(*) FILTER (WHERE source_id='__SOURCE_ID__' AND source_sha256='__SOURCE_SHA__')||' sources='||count(*) FROM spatial.postal_sources WHERE release_id='__RELEASE__';
SELECT 'cells='||count(*)||' purposes='||count(DISTINCT purpose)||' max_cell_points='||coalesce(max(public.ST_NPoints(canonical)),0)||' cells_list_sha256='||encode(sha256(convert_to(coalesce(string_agg(region_id||' '||encode(sha256(public.ST_AsEWKB(canonical,'NDR')),'hex')||E'\n','' ORDER BY region_id),''),'UTF8')),'hex') FROM spatial.postal_coverage WHERE release_id='__RELEASE__';
SELECT 'uncovered='||coalesce(string_agg(p.code,',' ORDER BY p.code),'')||' sampled='||count(*) FROM (VALUES __POINTS__) p(code,x,y) WHERE NOT EXISTS (SELECT FROM spatial.postal_coverage c WHERE c.release_id='__RELEASE__' AND c.purpose='product_supported' AND public.ST_Covers(c.canonical,public.ST_SetSRID(public.ST_MakePoint(p.x,p.y),4326)));
SELECT 'sample_total='||count(*) FROM (VALUES __POINTS__) p(code,x,y);
"""
# The validator's startup read (internal/areas NewCandidateValidator), timed as maps_spatial under the same read-only
# settings and 750 ms statement timeout: the edge refuses to start areas if it does not finish in time.
STARTUP_SQL = r"""BEGIN READ ONLY;
SET LOCAL ROLE maps_spatial; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='750ms';
\timing on
SELECT 'startup_cells='||count(*)||' startup_hash_bytes='||sum(length(h))||' startup_bounds='||(sum(x0+y0+x1+y1)>0) FROM (SELECT region_id,sha256(public.ST_AsEWKB(canonical,'NDR')),public.ST_XMin(canonical),public.ST_YMin(canonical),public.ST_XMax(canonical),public.ST_YMax(canonical) FROM spatial.postal_coverage WHERE release_id='__RELEASE__' AND purpose='product_supported' ORDER BY region_id LIMIT 4097) q(id,h,x0,y0,x1,y1);
\timing off
ROLLBACK;
"""
STARTUP_BUDGET_MS = 750


def pin_points():
    """(code, lon, lat): an interior point of each PIN polygon in national_services_check.py's 36-PIN sample."""
    features, _ = national_services_check.load_postal(json.loads(NATIONAL.read_text()))
    points = []
    for code in national_services_check.pin_sample(features):
        x, y = national_services_check.interior_point(features[code][1])
        points.append((code, float(x), float(y)))
    return points


def check_sql(document, points):
    values = ','.join(f"('{code}',{x!r}::float8,{y!r}::float8)" for code, x, y in points)
    if not all(code.isdigit() for code, _, _ in points):
        raise ValueError('sample codes are digits')
    return (CHECK_SQL.replace('__RELEASE__', document['release_id']).replace('__SOURCE_ID__', document['source_id'])
            .replace('__SOURCE_SHA__', document['source_sha256']).replace('__POINTS__', values))


def check_results(values, document, points):
    """Named booleans from the check output."""
    return dict(
        release=values.get('release') == '1' and values.get('kind') == 'admitted'
        and values.get('coverage_release') == document['release_id'],
        source=values.get('source') == '1' and values.get('sources') == '1',
        cells=values.get('cells') == str(document['cells']) and values.get('purposes') == '1',
        cell_hashes=values.get('cells_list_sha256') == document['cells_list_sha256'],
        cell_points=values.get('max_cell_points', 'x').isdigit() and int(values['max_cell_points']) <= MAX_POINTS,
        pin_sample=values.get('sample_total') == str(len(points)) and len(points) == national_services_check.PIN_SAMPLE
        and values.get('uncovered', None) == '',
        startup_within_budget=values.get('startup_cells') == str(document['cells'])
        and values.get('startup_hash_bytes') == str(32 * document['cells']) and values.get('startup_bounds') == 'true'
        and 0 < float(values.get('startup_ms', 'inf')) < STARTUP_BUDGET_MS)


def load(target, document):
    import stack
    script = (LOAD_SCRIPT.replace('__CELLS__', document['server_cells']).replace('__CELLS_SHA__', document['cells_sha256'])
              .replace('__COMPOSE__', stack.COMPOSE).replace('__RELEASE__', document['release_id'])
              .replace('__SOURCE_ID__', document['source_id']).replace('__SOURCE_SHA__', document['source_sha256']))
    output = remote.run(target, script, 'area_coverage', 'load', timeout=1800, root=True)
    values = report_values(output)
    if values.get('load') not in ('done', 'present'):
        raise SystemExit(f'load failed ({values.get("load")})')
    if values.get('load') == 'done' and values.get('inserted') != str(document['cells']):
        raise SystemExit('load inserted a different cell count')
    return dict(load=values['load'], inserted=values.get('inserted'))


def check(target, document):
    import stack
    points = pin_points()
    sql = check_sql(document, points)
    output = remote.run(target, f"""set -euo pipefail
{stack.COMPOSE} exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps <<'SQL'
{sql}SQL
""", 'area_coverage', 'check', timeout=600, root=True)
    startup = STARTUP_SQL.replace('__RELEASE__', document['release_id'])
    timed = remote.run(target, f"""set -euo pipefail
{stack.COMPOSE} exec -T database psql -X -q -At -v ON_ERROR_STOP=1 -U maps_bootstrap -d maps <<'SQL'
{startup}SQL
""", 'area_coverage', 'startup_timing', timeout=120, root=True)
    values = report_values(output)
    values.update(report_values(timed))
    times = [line.split()[1] for line in timed.splitlines() if line.startswith('Time: ')]
    values['startup_ms'] = times[0] if times else 'inf'
    return check_results(values, document, points), values


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('command', choices=('build', 'load', 'check', 'selftest'))
    args = parser.parse_args(argv)
    target = remote.load_target()
    if args.command == 'selftest':
        results, report, output = selftest(target)
        path = receipt('selftest', dict(results=results, report=report, output=output))
        print(json.dumps(dict(results=results, receipt=str(path)), indent=2))
        return 0 if all(results.values()) else 1
    if args.command == 'build':
        print(json.dumps(build(target), indent=2))
        return 0
    document = json.loads(MANIFEST.read_text())
    if args.command == 'load':
        result = load(target, document)
        print(json.dumps(dict(result, receipt=str(receipt('load', dict(manifest_sha256=hashlib.sha256(MANIFEST.read_bytes()).hexdigest(), **result)))), indent=2))
        return 0
    results, values = check(target, document)
    path = receipt('check', dict(manifest_sha256=hashlib.sha256(MANIFEST.read_bytes()).hexdigest(), results=results, values=values))
    print(json.dumps(dict(results=results, receipt=str(path)), indent=2))
    return 0 if all(results.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
