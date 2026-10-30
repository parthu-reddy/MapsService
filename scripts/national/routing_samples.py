#!/usr/bin/env python3
"""Inspect supplied OSM once for bounded, source-authored route sample oracles.

No native graph, import, source repair, default access certification or active
release is created. Run serially after the country builder, using pinned pyosmium.
"""
import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import resource
import secrets
import sys
import time

os.environ['OSMIUM_POOL_THREADS'] = '1'
import osmium

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/national'))
from verify_routing import Refusal, require, regular, sha, PROFILES
from owned_process import install_cancellation

# Code-owned public observation windows, not declared product/country coverage.
REGIONS = {'delhi': (77.20, 28.62), 'mumbai': (72.87, 19.07),
           'kolkata': (88.36, 22.57), 'chennai': (80.27, 13.08)}
MAX_NODES = 250000
WINDOW_HALF_WIDTH = .01


class SamplesReady(Exception):
    pass


def metres(a, b):
    lon1, lat1 = map(math.radians, a)
    lon2, lat2 = map(math.radians, b)
    angle = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 12742008.8 * math.asin(math.sqrt(min(1, angle)))


class Samples(osmium.SimpleHandler):
    def __init__(self, checkpoint=None):
        super().__init__()
        self.nodes, self.selected, self.search_canaries = {}, {}, {}
        self.node_count = self.way_count = 0
        self.checkpoint = checkpoint or (lambda handler,stage:None)

    def node(self, node):
        self.node_count += 1
        if self.node_count % 1000000 == 0:
            self.checkpoint(self,'nodes')
        if not node.location.valid():
            return
        lon, lat = node.location.lon, node.location.lat
        for name, (x, y) in REGIONS.items():
            if abs(lon-x) <= WINDOW_HALF_WIDTH and abs(lat-y) <= WINDOW_HALF_WIDTH:
                require(len(self.nodes) < MAX_NODES, 'SAMPLE_NODE_LIMIT')
                self.nodes[node.id] = (name, lon, lat)
                tags = dict(node.tags)
                if (name not in self.search_canaries and tags.get('name')
                        and len(tags['name'].encode()) <= 128
                        and tags.get('amenity') in ('cafe', 'library', 'hospital', 'school')
                        and tags.get('access', 'yes') in ('yes', 'public', 'permissive')
                        and not any(ord(c) < 32 for c in tags['name'])):
                    self.search_canaries[name] = {'region': name, 'osm_type': 'node',
                                                  'osm_id': str(node.id), 'query': tags['name'],
                                                  'lon': lon, 'lat': lat, 'tags': tags}
                return

    def way(self, way):
        self.way_count += 1
        if self.way_count % 100000 == 0:
            self.checkpoint(self,'ways')
        tags = dict(way.tags)
        if tags.get('highway') != 'residential' or not tags.get('name') or len(way.nodes) > 2048:
            return
        access = ['access', 'vehicle', 'motor_vehicle', 'motorcar', 'hgv', 'bicycle', 'foot']
        if any(tags.get(key, 'yes') not in ('yes', 'designated', 'permissive') for key in access):
            return
        if tags.get('oneway', 'no') != 'no' or tags.get('junction') or any(key.endswith(':conditional') for key in tags):
            return
        if any(key in tags for key in ['maxheight', 'maxweight', 'maxaxleload', 'maxwidth', 'maxlength', 'ford', 'bridge', 'tunnel']):
            return
        if tags.get('layer', '0') != '0':
            return
        for left, right in zip(way.nodes, list(way.nodes)[1:]):
            a, b = self.nodes.get(left.ref), self.nodes.get(right.ref)
            if a is None or b is None or a[0] != b[0] or a[1:] == b[1:]:
                continue
            name = a[0]
            if name in self.selected and int(self.selected[name]['osm_way_id']) <= way.id:
                continue
            distance = metres(a[1:], b[1:])
            if not 60 <= distance <= 250:
                continue
            # Interior samples avoid testing an unrelated intersection snap.
            start = [a[i] + .2*(b[i]-a[i]) for i in (1, 2)]
            end = [a[i] + .8*(b[i]-a[i]) for i in (1, 2)]
            length = metres(start, end)
            self.selected[name] = {'osm_way_id': str(way.id), 'name': tags['name'],
                                   'source_node_ids': [str(left.ref), str(right.ref)],
                                   'source_segment': [list(a[1:]), list(b[1:])],
                                   'sample_points': [start, end], 'direct_metres': length,
                                   'tags': tags}
            self.checkpoint(self,'source_segment_selected')
            if set(self.selected) == set(REGIONS) and set(self.search_canaries) == set(REGIONS):
                raise SamplesReady()
            break

    def corpus(self, source):
        require(set(self.selected) == set(REGIONS), 'SOURCE_SAMPLES_MISSING')
        cases = []
        for region in sorted(REGIONS):
            row = self.selected[region]
            for profile in sorted(PROFILES):
                cases.append({'id': region+'_'+profile, 'profile': profile,
                              'locations': [dict(zip(['lon', 'lat'], point)) for point in row['sample_points']],
                              'min_metres': max(1, row['direct_metres']*.97-2),
                              'max_metres': row['direct_metres']*1.03+2,
                              'expected_way_ids': [row['osm_way_id']]})
        return {'schema_version': 1, 'scope': 'public_source_samples',
                'source_sha256': source, 'cases': cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--source-sha256', required=True)
    parser.add_argument('--evidence', required=True, type=Path)
    args = parser.parse_args()
    at, rid, stage = time.monotonic(), secrets.token_hex(8), 'input_integrity'
    source, out = args.source.absolute(), args.evidence.absolute()
    require(out.parent.resolve() == out.parent and not out.exists(), 'UNSAFE_EVIDENCE_OUTPUT')
    out.mkdir()
    report = {'operation': 'country_route_source_samples', 'run_id': rid, 'status': 'running',
              'scope': 'Four public windows and simple original road-segment samples; no coverage, access legality or national quality admission', 'production_admitted': False}
    install_cancellation()
    handler = None
    try:
        require(importlib.metadata.version('osmium') == '4.3.2', 'PINNED_PARSER_REQUIRED')
        regular(source)
        require(0 < source.stat().st_size <= 2 << 30, 'SOURCE_SIZE_LIMIT')
        require(sha(source) == args.source_sha256, 'INPUT_IDENTITY_CHANGED')
        before = source.stat()
        stage = 'bounded_source_inspection'
        def checkpoint(active,stage):
            # Small public observations survive a native parser join timeout.
            progress={'complete':False,'stage':stage,'elapsed_seconds':time.monotonic()-at,
                      'nodes_inspected':active.node_count,'ways_inspected':active.way_count,
                      'retained_window_nodes':len(active.nodes),'roads':active.selected,'search':active.search_canaries}
            temporary=out/'progress.tmp'
            temporary.write_text(json.dumps(progress,indent=2)+'\n')
            temporary.replace(out/'progress.json')
        handler = Samples(checkpoint)
        complete = True
        try:
            handler.apply_file(str(source), locations=False)
        except SamplesReady:
            complete = False
        stage = 'source_sample_oracles'
        data = handler.corpus(args.source_sha256)
        after = source.stat()
        require((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns)
                and sha(source) == args.source_sha256, 'INPUT_IDENTITY_CHANGED')
        (out / 'corpus.json').write_text(json.dumps(data, indent=2) + '\n')
        (out / 'source-excerpts.json').write_text(json.dumps(handler.selected, indent=2) + '\n')
        search = {'schema_version': 1, 'source_sha256': args.source_sha256,
                  'scope': 'public_source_point_canaries',
                  'complete_windows': set(handler.search_canaries) == set(REGIONS),
                  'cases': [handler.search_canaries[name] for name in sorted(handler.search_canaries)]}
        (out / 'search-canaries.json').write_text(json.dumps(search, indent=2) + '\n')
        report.update(status='passed', source_sha256=args.source_sha256, source_bytes=before.st_size,
                      source_scan_complete=complete,
                      scan_stop_reason='end_of_source' if complete else 'all_public_sample_windows_satisfied',
                      nodes_inspected=handler.node_count, ways_inspected=handler.way_count,
                      retained_window_nodes=len(handler.nodes), cases=len(data['cases']),
                      max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024),
                      inputs_sha256={str(source):args.source_sha256, str(Path(__file__).resolve()):sha(Path(__file__).resolve()),
                                     str(ROOT/'scripts/national/verify_routing.py'):sha(ROOT/'scripts/national/verify_routing.py'),
                                     str(ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock'):sha(ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock')},
                      search_sample_windows=len(handler.search_canaries),
                      artifacts_sha256={name:sha(out/name) for name in ['corpus.json', 'source-excerpts.json', 'search-canaries.json']})
    except BaseException as error:
        report.update(status='failed', stage=stage, cause=str(error) if isinstance(error, Refusal) else ('CANCELLED_OR_DEADLINE' if isinstance(error,RuntimeError) else 'SOURCE_INSPECTION_UNAVAILABLE'))
    finally:
        if handler is not None:
            report.update(nodes_inspected=handler.node_count, ways_inspected=handler.way_count,
                          retained_window_nodes=len(handler.nodes), window_half_width_degrees=WINDOW_HALF_WIDTH,
                          selected_road_windows=sorted(handler.selected), search_sample_windows=sorted(handler.search_canaries))
            if report['status'] != 'passed':
                # Keep small public-source observations from an incomplete pass;
                # they are explicitly not sealed source/corpus admission.
                (out/'partial-source-excerpts.json').write_text(json.dumps({'complete':False,'roads':handler.selected,'search':handler.search_canaries},indent=2)+'\n')
        report.update(elapsed_seconds=time.monotonic()-at, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','operation','run_id','stage','cause','elapsed_seconds'] if k in report}))
    return 0 if report['status']=='passed' else 1


if __name__ == '__main__':
    at, correlation = time.monotonic(), secrets.token_hex(8)
    try:
        raise SystemExit(main())
    except Refusal as error:
        print(json.dumps({'status':'failed','operation':'country_route_source_samples','run_id':correlation,'elapsed_seconds':time.monotonic()-at,'stage':'evidence_preflight','cause':str(error)}))
        raise SystemExit(1)
