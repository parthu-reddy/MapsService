#!/usr/bin/env python3
"""Read the places of an Overture Maps parquet file for the type-ahead index. Needs DuckDB 1.5 (offline, no extensions).

    PYTHONPATH=.tools/duckdb/1.5.3 python3.12 scripts/national/suggest_overture.py PLACES.parquet NEW_OUTPUT_DIR

Writes overture.ndjson, one place a line and the surest first, and overture.json with the source hash, the counts of what was
left out and the licences. A place is left out when it is closed, when Overture's own confidence that it exists is under
MIN_CONFIDENCE, or when its name is only digits or longer than 80 characters (advertising text).
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import duckdb

MIN_CONFIDENCE = 0.4
# The page's own categories (apps/web/src/search/categories.ts); every other place keeps Overture's word for it.
CATEGORIES = {
    'cafe': 'amenity:cafe', 'coffee_shop': 'amenity:cafe', 'library': 'amenity:library', 'hospital': 'amenity:hospital', 'general_hospital': 'amenity:hospital',
    'specialty_hospital': 'amenity:hospital', 'elementary_school': 'amenity:school', 'middle_school': 'amenity:school', 'high_school': 'amenity:school',
    'pharmacy_and_drug_store': 'amenity:pharmacy', 'superstore': 'shop:supermarket', 'museum': 'tourism:museum', 'park': 'leisure:park',
}
REASONS = {
    'closed': "operating_status in ('permanently_closed','temporarily_closed')",
    'low_confidence': f'confidence is null or confidence < {MIN_CONFIDENCE}',
    'name': "trim(coalesce(name,'')) = '' or length(name) > 80 or regexp_full_match(name, '[0-9 +()./-]+')",
}


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(mode=0o700)
    started = time.time()
    db = duckdb.connect()
    db.execute("set memory_limit='4GB'; set threads=6; set enable_progress_bar=false; set autoinstall_known_extensions=false; set autoload_known_extensions=false")
    db.execute(f"set temp_directory='{out}/tmp'")
    db.execute('create view places as select * from read_parquet(?)' .replace('?', "'" + str(source).replace("'", "''") + "'"))
    # The first reason that applies, so that the counts add up to the rows read.
    reason = 'case ' + ' '.join(f"when {test} then '{name}'" for name, test in REASONS.items()) + " else 'kept' end"
    counts = dict(db.execute(f'select {reason} r, count(*) from places group by 1 order by 1').fetchall())
    category = 'case basic_category ' + ' '.join(f"when '{k}' then '{v}'" for k, v in CATEGORIES.items()) + " else 'overture:' || coalesce(basic_category, 'place') end"
    db.execute(f"""copy (
        select id, {category} as category, trim(name) as name, names.common as names, round(confidence, 3) as confidence,
          [round((xmin::double + xmax) / 2, 6), round((ymin::double + ymax) / 2, 6)] as point,
          coalesce(trim(addresses[1].freeform), '') as address, coalesce(trim(addresses[1].locality), '') as locality,
          coalesce(addresses[1].region, '') as region, coalesce(addresses[1].postcode, '') as postcode, coalesce(websites[1], '') as website
        from places where {reason} = 'kept' order by confidence desc, id) to '{out}/overture.ndjson' (format json)""")
    licences = db.execute("""select s.dataset, s.license, count(*) from (select unnest(sources) s from places) where s.property = '' group by all order by 3 desc""").fetchall()
    with open(source, 'rb') as f:
        source_sha = hashlib.file_digest(f, 'sha256').hexdigest()
    with open(out / 'overture.ndjson', 'rb') as f:
        rows_sha = hashlib.file_digest(f, 'sha256').hexdigest()
    done = {'source_sha256': source_sha, 'source_bytes': source.stat().st_size, 'rows_sha256': rows_sha, 'min_confidence': MIN_CONFIDENCE, 'counts': counts,
            'read': sum(counts.values()), 'sources': [dict(zip(('dataset', 'licence', 'places'), row)) for row in licences], 'duckdb': duckdb.__version__, 'seconds': round(time.time() - started, 1)}
    (out / 'overture.json').write_text(json.dumps(done, indent=1) + '\n')
    print(json.dumps({'operation': 'suggest_overture', 'stage': 'complete', **done}))


if __name__ == '__main__':
    main()
