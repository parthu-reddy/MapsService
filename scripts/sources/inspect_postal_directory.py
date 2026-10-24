#!/usr/bin/env python3
"""Read-only CSV inventory; counts and coordinate diagnostics never admit a source."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
import sys

FIELDS = ('circlename', 'regionname', 'divisionname', 'officename', 'pincode',
          'officetype', 'delivery', 'district', 'statename', 'latitude', 'longitude')
KEY_FIELDS = FIELDS[:6] + ('district', 'statename')
UNKNOWN = {'', 'NA', 'N/A', 'NULL', 'NONE'}


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(262144), b''):
            digest.update(block)
    return digest.hexdigest()


def inspect(path, *, max_bytes=50_000_000, max_rows=500_000, boundary_index=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Input must be an existing regular file, not a symlink')
    if path.stat().st_size > max_bytes:
        raise ValueError('CSV exceeds read-only inspection byte budget')
    before = sha(path)
    counts, coordinates = Counter(), Counter()
    pins, delivery_pins, names = Counter(), {}, set()
    full_rows, keys = Counter(), Counter()
    distributions = {key: Counter() for key in ('officetype', 'delivery', 'statename', 'circlename')}
    missing, whitespace, examples = Counter(), Counter(), {}
    bbox = None

    def sample(kind, record, row_number):
        rows = examples.setdefault(kind, [])
        if len(rows) < 5:
            rows.append({'csv_record': row_number, **{k: record[k] for k in
                         ('officename', 'pincode', 'statename', 'latitude', 'longitude')}})

    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader, [])
        if len(header) != len(set(header)) or set(header) != set(FIELDS):
            raise ValueError('Unexpected or duplicate CSV fields: ' + repr(header))
        for row_number, values in enumerate(reader, 2):
            counts['data_records'] += 1
            if counts['data_records'] > max_rows:
                raise ValueError('CSV exceeds read-only inspection record budget')
            if len(values) != len(header):
                counts['malformed_width_records'] += 1
                continue
            raw = dict(zip(header, values))
            row = {k: v.strip() for k, v in raw.items()}
            counts['well_formed_records'] += 1
            full_rows[hashlib.sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()] += 1
            keys[tuple(row[k] for k in KEY_FIELDS)] += 1
            names.add(row['officename'])
            for key, value in row.items():
                missing[key] += value.upper() in UNKNOWN
                whitespace[key] += raw[key] != value
            for key, counter in distributions.items():
                counter[row[key]] += 1
            pin = row['pincode']
            if re.fullmatch(r'[1-9][0-9]{5}', pin):
                pins[pin] += 1
                delivery_pins.setdefault(row['delivery'], set()).add(pin)
            else:
                counts['invalid_pin_records'] += 1
                sample('invalid_pin', row, row_number)
            lat, lon = row['latitude'], row['longitude']
            absent = (lat.upper() in UNKNOWN, lon.upper() in UNKNOWN)
            if any(absent):
                coordinates['missing_pair' if all(absent) else 'missing_one'] += 1
                sample('missing_coordinate', row, row_number)
                continue
            try:
                lat, lon = float(lat), float(lon)
            except ValueError:
                coordinates['non_numeric'] += 1
                sample('non_numeric_coordinate', row, row_number)
                continue
            if not math.isfinite(lat) or not math.isfinite(lon):
                coordinates['non_finite'] += 1
                sample('non_finite_coordinate', row, row_number)
            elif not (-90 <= lat <= 90 and -180 <= lon <= 180):
                coordinates['outside_world_range'] += 1
                sample('outside_world_range', row, row_number)
            else:
                coordinates['finite_world_range_pair'] += 1
                if bbox is None:
                    bbox = [lon, lat, lon, lat]
                else:
                    bbox = [min(bbox[0], lon), min(bbox[1], lat), max(bbox[2], lon), max(bbox[3], lat)]
                if lat == 0 or lon == 0:
                    coordinates['zero_axis_pair'] += 1
                    sample('zero_axis', row, row_number)
                # Diagnostic only. This box neither depicts nor admits a national boundary.
                if not (5 <= lat <= 38 and 65 <= lon <= 100):
                    coordinates['outside_coarse_diagnostic_box'] += 1
                    sample('outside_coarse_diagnostic_box', row, row_number)
    if sha(path) != before:
        raise ValueError('Input changed during inspection; do not use partial inventory')
    result = {
        'scope': 'Read-only directory inventory; no import, inferred office IDs, coordinate repair or source admission',
        'source': {'path': str(path), 'bytes': path.stat().st_size, 'sha256': before},
        'columns': header, 'counts': dict(counts), 'unique_valid_pins': len(pins),
        'unique_office_name_strings': len(names),
        'candidate_key_fields': list(KEY_FIELDS),
        'candidate_keys': len(keys), 'candidate_key_collision_groups': sum(n > 1 for n in keys.values()),
        'candidate_key_extra_records': sum(n - 1 for n in keys.values()),
        'exact_duplicate_extra_records': sum(n - 1 for n in full_rows.values()),
        'pins_with_multiple_records': sum(n > 1 for n in pins.values()),
        'largest_pin_record_counts': pins.most_common(10),
        'unique_pins_by_delivery_status': {k: len(v) for k, v in sorted(delivery_pins.items())},
        'distributions': {k: dict(sorted(v.items())) for k, v in distributions.items()},
        'missing_or_unknown_fields': dict(missing), 'fields_with_outer_whitespace': dict(whitespace),
        'coordinate_diagnostics': dict(coordinates), 'finite_world_range_bbox_lon_lat': bbox,
        'coarse_diagnostic_box_lon_lat': [65, 5, 100, 38],
        'examples': examples, 'crs': 'not_declared_in_CSV; field names do not establish datum',
        'production_admitted': False,
    }
    if boundary_index is not None:
        if boundary_index.is_symlink() or boundary_index.stat().st_size > 20_000_000:
            raise ValueError('Boundary index exceeds inspection budget or is a symlink')
        index_sha = sha(boundary_index)
        index = json.loads(boundary_index.read_text())
        boundary_pins = {record['pin'] for record in index}
        if any(not isinstance(p, str) or not re.fullmatch(r'[1-9][0-9]{5}', p) for p in boundary_pins):
            raise ValueError('Boundary index has invalid PIN identifiers')
        if sha(boundary_index) != index_sha:
            raise ValueError('Boundary index changed during inspection')
        result['boundary_pin_comparison'] = {
            'index_path': str(boundary_index), 'index_sha256': index_sha,
            'boundary_records': len(index), 'unique_boundary_pins': len(boundary_pins),
            'shared_pins': len(pins.keys() & boundary_pins),
            'directory_only_pins': sorted(pins.keys() - boundary_pins),
            'boundary_only_pins': sorted(boundary_pins - pins.keys()),
            'note': 'Identifier set comparison only; not a spatial join, version reconciliation or completeness approval',
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    parser.add_argument('--boundary-index', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.resolve() in {args.csv.resolve(), args.boundary_index.resolve() if args.boundary_index else None}:
        parser.error('Output must not overwrite either source')
    result = {'at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'argv': sys.argv,
              'tool_sha256': sha(Path(__file__)), 'production_admitted': False}
    try:
        result.update(inspect(args.csv, boundary_index=args.boundary_index))
        result['outcome'] = 'inspected_not_admitted'
    except Exception as exc:
        result.update(outcome='failed', error=type(exc).__name__ + ': ' + str(exc))
    # A new path is required so a failed or earlier review cannot be overwritten.
    with args.output.open('x') as output:
        json.dump(result, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write('\n')
    print(json.dumps({'report': str(args.output), 'outcome': result['outcome'],
                      'counts': result.get('counts'), 'error': result.get('error')}))
    return result['outcome'] == 'failed'


if __name__ == '__main__':
    raise SystemExit(main())
