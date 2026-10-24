#!/usr/bin/env python3
"""Self-authored geometry cases; independent GeographicLib WGS84 oracles."""
from pathlib import Path
import json
import sys
import geographiclib
from geographiclib.geodesic import Geodesic


def ring(x, y, width, height=None):
    height = width if height is None else height
    return [[x, y], [x+width, y], [x+width, y+height], [x, y+height], [x, y]]


def polygon(*rings):
    return dict(type='Polygon', coordinates=list(rings))


def metrics(geometry):
    parts = [geometry['coordinates']] if geometry['type'] == 'Polygon' else geometry['coordinates']
    area = perimeter = 0
    for part in parts:
        for index, points in enumerate(part):
            oracle = Geodesic.WGS84.Polygon()
            for lon, lat in points:
                oracle.AddPoint(lat, lon)
            _, boundary, signed = oracle.Compute(False, True)
            area += abs(signed) * (-1 if index else 1)
            perimeter += boundary
    return dict(area_m2=area, perimeter_m=perimeter)


def main():
    hole = ring(77, 12, .1)
    coverage = [
        dict(id='west', purpose='product_supported', geometry=polygon(ring(76, 11, 1.5, 3), hole)),
        dict(id='east', purpose='product_supported', geometry=polygon(ring(77.5, 11, .5, 3))),
        dict(id='island', purpose='product_supported', geometry=polygon(ring(79, 12, .2))),
        dict(id='north', purpose='product_supported', geometry=polygon(ring(76, 27, 2, 3))),
        dict(id='political', purpose='political_display', geometry=polygon(ring(70, 0, 20, 40))),
    ]
    cases = []

    def case(name, g, code='', status=422):
        item = dict(id=name, geometry=g, code=code, status=status if code else 0)
        if not code:
            item.update(metrics(g))
        cases.append(item)

    case('hole_precision_12', polygon(ring(76.20000000012345, 12.20000000023456, .02), ring(76.20500000012345, 12.20500000023456, .005)))
    case('metric_28', polygon(ring(77.20000000012345, 28.20000000023456, .02), ring(77.20500000012345, 28.20500000023456, .005)))
    case('multipart_hole_island', dict(type='MultiPolygon', coordinates=[cases[0]['geometry']['coordinates'], [ring(79.02, 12.02, .02)]]))
    case('outer_boundary', polygon(ring(76, 11, .01)))
    case('hole_boundary', polygon([[76.9, 12], [77, 12], [77, 12.05], [76.9, 12.05], [76.9, 12]]))
    case('supported_island', polygon(ring(79.01, 12.01, .02)))
    case('union_required', polygon(ring(77.49, 12.5, .02)))
    case('coverage_hole_excluded', polygon(ring(76, 11, 2, 3), hole))
    case('centroid_inside_vertex_out', polygon(ring(77.98, 12.5, .03)), 'OUT_OF_COVERAGE')
    case('surrounds_coverage_hole', polygon(ring(76.9, 11.9, .3)), 'OUT_OF_COVERAGE')
    case('inside_coverage_hole', polygon(ring(77.01, 12.01, .02)), 'OUT_OF_COVERAGE')
    case('endpoints_inside_crosses_gap', polygon(ring(77.9, 12.05, 1.2, .01)), 'OUT_OF_COVERAGE')
    case('political_only', polygon(ring(75, 12, .01)), 'OUT_OF_COVERAGE')
    case('remote_part_out', dict(type='MultiPolygon', coordinates=[[ring(76.2, 12.2, .01)], [ring(75, 12, .01)]]), 'OUT_OF_COVERAGE')
    case('bowtie', polygon([[76.2,12.2],[76.22,12.22],[76.2,12.22],[76.22,12.2],[76.2,12.2]]), 'INVALID_GEOMETRY')
    case('collapsed', polygon([[76.2,12.2],[76.21,12.2],[76.22,12.2],[76.2,12.2]]), 'INVALID_GEOMETRY')
    case('hole_outside_shell', polygon(ring(76.2,12.2,.01), ring(76.3,12.3,.01)), 'INVALID_GEOMETRY')
    case('overlapping_parts', dict(type='MultiPolygon', coordinates=[[ring(76.2,12.2,.02)], [ring(76.21,12.21,.02)]]), 'INVALID_GEOMETRY')
    result = dict(schema_version=1, source='self-authored synthetic; no India/source-rights claim', oracle='Python GeographicLib '+geographiclib.__version__+' WGS84 Polygon.Compute; independent process and code from PostGIS', tolerance=dict(area_absolute_m2=.002, area_relative=1e-9, perimeter_absolute_m=.00001), coverage=coverage, cases=cases)
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')


if __name__ == '__main__':
    main()
