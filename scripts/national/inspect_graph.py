#!/usr/bin/env python3
"""Bounded read-only Valhalla 3.9.3 initial-graph reference diagnostics.

Only inspect failed, inactive attempts. This is not a graph format reader for
the application, native enhancement/resume, source repair or admission command.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import secrets
import struct
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/national'))
from verify_routing import Refusal, require, regular, document, sha, TILE
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import install_cancellation

HEADER_BYTES, NODE_BYTES, TRANSITION_BYTES, EDGE_BYTES = 272, 32, 8, 48
ID_MASK = (1 << 21)-1


def header(raw, size):
    # Sizes/bitfields are from the retained pinned upstream headers; offsets
    # are independently checked on authored fields and a known tiny native tile.
    require(len(raw) == HEADER_BYTES and raw[16:32].split(b'\0')[0] == b'3.9.1', 'UNSUPPORTED_TILE_HEADER')
    graph = struct.unpack_from('<Q', raw)[0] & ((1 << 46)-1)
    counts = struct.unpack_from('<Q', raw, 40)[0]
    nodes, edges = counts & ID_MASK, (counts >> 21) & ID_MASK
    transitions = struct.unpack_from('<I', raw, 48)[0] & ((1 << 22)-1)
    offset = HEADER_BYTES + NODE_BYTES*nodes + TRANSITION_BYTES*transitions
    require(graph >> 25 == 0 and offset + EDGE_BYTES*edges <= size, 'INVALID_TILE_LAYOUT')
    return graph, nodes, edges, offset


def references(data, tiles):
    require(len(data) % EDGE_BYTES == 0, 'INVALID_EDGE_BLOCK')
    missing = []
    for offset in range(0, len(data), EDGE_BYTES):
        end = struct.unpack_from('<Q', data, offset)[0] & ((1 << 46)-1)
        base, node = end & ((1 << 25)-1), end >> 25
        if base not in tiles or node >= tiles[base]:
            missing.append((offset // EDGE_BYTES, end))
    return missing


def node_spans(data, edge_count, admin_count):
    require(len(data) % NODE_BYTES == 0, 'INVALID_NODE_BLOCK')
    invalid = []
    for offset in range(0, len(data), NODE_BYTES):
        word = struct.unpack_from('<Q', data, offset+8)[0]
        start, count, admin = word & ID_MASK, (word >> 21) & 127, (word >> 28) & 4095
        if count == 0 or start+count > edge_count or admin >= admin_count:
            invalid.append((offset // NODE_BYTES, start, count, admin))
    return invalid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--failure-sha256', required=True)
    parser.add_argument('--pins-sha256', required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    args = parser.parse_args()
    started, rid = time.monotonic(), secrets.token_hex(8)
    build, out = args.build.absolute(), args.evidence.absolute()
    require(build.resolve() == build and build.is_dir() and out.parent.resolve() == out.parent
            and not out.exists() and not out.is_relative_to(build) and not build.is_relative_to(out), 'UNSAFE_INPUT')
    out.mkdir()
    install_cancellation()
    report = {'status':'running', 'operation':'failed_country_graph_references', 'run_id':rid,
              'scope':'Initial binary header/edge-target diagnostics only; not native semantic validation or proof of the faulting instruction', 'production_admitted':False}
    try:
        failure = document(build/'failure.json',65536,args.failure_sha256)
        pins = document(build/'pins.json',65536,args.pins_sha256)
        require(failure.get('activated') is False and failure.get('run_id') == pins.get('run_id')
                and not (build/'build.json').exists(), 'FAILED_INACTIVE_ATTEMPT_REQUIRED')
        files = sorted((build/'tiles').rglob('*.gph'))
        require(1 <= len(files) <= 100000, 'GRAPH_FILE_LIMIT')
        tiles, records = {}, []
        total = 0
        for path in files:
            regular(path)
            require(TILE.fullmatch(str(path.relative_to(build))), 'INVALID_TILE_PATH')
            size = path.stat().st_size
            require(HEADER_BYTES <= size <= 512 << 20, 'GRAPH_FILE_LIMIT')
            total += size
            require(total <= 32 << 30, 'GRAPH_BYTE_LIMIT')
            with path.open('rb') as file:
                raw = file.read(HEADER_BYTES)
                graph, nodes, edges, offset = header(raw, size)
            admins = (struct.unpack_from('<Q',raw,72)[0] >> 24) & 65535
            require(struct.unpack_from('<I',raw,224)[0] == size, 'TILE_DECLARED_SIZE_MISMATCH')
            require(graph not in tiles, 'DUPLICATE_TILE_ID')
            level, tile = graph & 7, (graph >> 3) & ((1 << 22)-1)
            path_tile = int(''.join(path.relative_to(build/'tiles'/str(level)).with_suffix('').parts))
            require(tile == path_tile, 'TILE_PATH_IDENTITY_MISMATCH')
            tiles[graph] = nodes
            records.append((path, graph, nodes, edges, offset, admins, path.stat()))
        invalid, invalid_nodes, edge_count, hashes = [], [], 0, {}
        for path, graph, nodes, edges, offset, admins, before in records:
            hashes[str(path.relative_to(build))] = sha(path)
            with path.open('rb') as file:
                file.seek(HEADER_BYTES)
                for start in range(0,nodes,4096):
                    count = min(4096,nodes-start)
                    raw = file.read(count*NODE_BYTES)
                    require(len(raw) == count*NODE_BYTES, 'TILE_IDENTITY_CHANGED')
                    for index, edge, span, admin in node_spans(raw,edges,admins):
                        require(len(invalid_nodes)<10000,'INVALID_REFERENCE_LIMIT')
                        invalid_nodes.append({'tile':str(path.relative_to(build)),'node':start+index,'edge_index':edge,'edge_count':span,'admin_index':admin,'admin_count':admins})
                file.seek(offset)
                for start in range(0, edges, 4096):
                    count = min(4096, edges-start)
                    raw = file.read(count*EDGE_BYTES)
                    require(len(raw) == count*EDGE_BYTES, 'TILE_IDENTITY_CHANGED')
                    for index, target in references(raw, tiles):
                        require(len(invalid) < 10000, 'INVALID_REFERENCE_LIMIT')
                        invalid.append({'tile':str(path.relative_to(build)), 'edge':start+index,
                                        'target_level':target & 7, 'target_tile':(target >> 3) & ((1 << 22)-1), 'target_node':target >> 25})
            after = path.stat()
            require((before.st_ino,before.st_size,before.st_mtime_ns) == (after.st_ino,after.st_size,after.st_mtime_ns), 'TILE_IDENTITY_CHANGED')
            edge_count += edges
        document(build/'failure.json',65536,args.failure_sha256)
        document(build/'pins.json',65536,args.pins_sha256)
        (out/'tile-hashes.json').write_text(json.dumps(hashes,indent=2)+'\n')
        (out/'invalid-references.json').write_text(json.dumps(invalid,indent=2)+'\n')
        (out/'invalid-nodes.json').write_text(json.dumps(invalid_nodes,indent=2)+'\n')
        report.update(status='inspection_completed', tile_files=len(files), graph_bytes=total,
                      nodes=sum(tiles.values()), directed_edges=edge_count, invalid_target_references=len(invalid),
                      invalid_node_or_admin_references=len(invalid_nodes),
                      inputs_sha256={'failure.json':args.failure_sha256,'pins.json':args.pins_sha256,'scripts/national/inspect_graph.py':sha(Path(__file__).resolve())},
                      artifacts_sha256={name:sha(out/name) for name in ['tile-hashes.json','invalid-references.json','invalid-nodes.json']})
    except BaseException as error:
        report.update(status='failed',cause=str(error) if isinstance(error,Refusal) else 'GRAPH_INSPECTION_UNAVAILABLE')
    finally:
        report.update(elapsed_seconds=time.monotonic()-started,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','operation','run_id','cause','elapsed_seconds','invalid_target_references'] if k in report}))
    return 0 if report['status']=='inspection_completed' else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Refusal as error:
        print(json.dumps({'status':'failed','operation':'failed_country_graph_references','stage':'input_preflight','cause':str(error)}))
        raise SystemExit(1)
