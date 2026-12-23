#!/usr/bin/env python3
"""Generate the map bundle's glyph ranges from the ten pinned fonts, with the pinned Martin, once.

    python3 scripts/mapassets/glyphs.py generate   # writes .tools/mapassets/glyphs/<run>/ and scripts/mapassets/glyph-lock.json
    python3 scripts/mapassets/glyphs.py check      # every locked range file exists and matches its hash (exit 1 if not)

The bundle carries one PBF for every 256-codepoint range in which any pinned font has a glyph (`ranges()` reads each
font's cmap), so MapLibre never asks maps-assets for a range it does not have. On 6 December 2026 staging answered 404
for 256-511 (accented Latin) and 8192-8447 (dashes, quotes): the bundle then held only 0-255, 2304-2559 and 3072-3327.

Each range is fetched per font from Martin and merged in the declared fallback order, first font wins (CP-013: Martin's
composite response repeats glyph IDs). Nothing is downloaded; Martin runs locally, read-only, on loopback, with no network.
"""
import argparse
import datetime
import hashlib
import json
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT/'experiments/P02/cartographic/fonts'
# Each Indian script and its Unicode block. The styles declare one font file per script for that block, because a letter
# with its vowel signs is drawn from a font and never from a PBF.
SCRIPTS = {'Devanagari': 'U+0900-097F', 'Kannada': 'U+0C80-0CFF', 'Tamil': 'U+0B80-0BFF', 'Telugu': 'U+0C00-0C7F',
           'Malayalam': 'U+0D00-0D7F', 'Bengali': 'U+0980-09FF', 'Gujarati': 'U+0A80-0AFF', 'Gurmukhi': 'U+0A00-0A7F',
           'Oriya': 'U+0B00-0B7F'}
STACK = ['Noto Sans Regular', *(f'Noto Sans {script} Regular' for script in SCRIPTS)]
FILES = ['NotoSans-Regular.ttf', *(f'NotoSans{script}-Regular.ttf' for script in SCRIPTS)]
# The upstream image the staging Martin pin is built from (deploy/pins/martin.env MARTIN_SOURCE).
MARTIN = 'ghcr.io/maplibre/martin:2.0.0@sha256:9659eacbf8b5f5c0dcba6f011dd79d05d3e0cb6d32134202f43af5d8cb25b86d'
LOCK = ROOT/'scripts/mapassets/glyph-lock.json'
OUT = ROOT/'.tools/mapassets/glyphs'
PORT = 8798


def sha(data):
    return hashlib.sha256(data).hexdigest()


def cmap(path):
    """Codepoints a TrueType font maps (cmap subtables of format 4 and 12)."""
    b = Path(path).read_bytes()
    count = struct.unpack('>H', b[4:6])[0]
    tables = {b[12+16*i:16+16*i].decode('latin-1'): struct.unpack('>II', b[20+16*i:28+16*i]) for i in range(count)}
    base = tables['cmap'][0]
    points = set()
    for i in range(struct.unpack('>H', b[base+2:base+4])[0]):
        _, _, offset = struct.unpack('>HHI', b[base+4+8*i:base+12+8*i])
        s = base + offset
        kind = struct.unpack('>H', b[s:s+2])[0]
        if kind == 4:
            segments = struct.unpack('>H', b[s+6:s+8])[0] // 2
            ends = struct.unpack(f'>{segments}H', b[s+14:s+14+2*segments])
            starts = struct.unpack(f'>{segments}H', b[s+16+2*segments:s+16+4*segments])
            for first, last in zip(starts, ends):
                if first != 0xFFFF:
                    points.update(range(first, last + 1))
        elif kind == 12:
            for g in range(struct.unpack('>I', b[s+12:s+16])[0]):
                first, last, _ = struct.unpack('>III', b[s+16+12*g:s+28+12*g])
                points.update(range(first, last + 1))
    return points


def ranges(fonts=FONTS):
    """Starts of every 256-codepoint range (below U+10000, MapLibre's glyph space) any pinned font covers."""
    return sorted({p // 256 * 256 for name in FILES for p in cmap(Path(fonts)/name) if p < 0x10000})


def varint(b, i):
    value = shift = 0
    while True:
        byte = b[i]
        i += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, i
        shift += 7


def fields(b):
    """(number, wire type, value) of one protobuf message; length-delimited values as bytes."""
    i, out = 0, []
    while i < len(b):
        key, i = varint(b, i)
        number, kind = key >> 3, key & 7
        if kind == 0:
            value, i = varint(b, i)
        elif kind == 2:
            size, i = varint(b, i)
            value, i = b[i:i+size], i + size
        elif kind == 5:
            value, i = b[i:i+4], i + 4
        elif kind == 1:
            value, i = b[i:i+8], i + 8
        else:
            raise ValueError('unsupported wire type')
        out.append((number, kind, value))
    if i != len(b):
        raise ValueError('truncated message')
    return out


def records(block, start):
    """glyph id -> encoded glyph of one font's range; rejects ids out of range or repeated within the font."""
    stacks = [v for n, k, v in fields(block) if n == 1 and k == 2]
    if len(stacks) != 1:
        raise ValueError('expected one fontstack')
    found = {}
    for n, k, v in fields(stacks[0]):
        if n == 3 and k == 2:
            ids = [value for number, kind, value in fields(v) if number == 1 and kind == 0]
            if len(ids) != 1 or not start <= ids[0] < start + 256 or ids[0] in found:
                raise ValueError('invalid or repeated glyph id')
            found[ids[0]] = v
    return found


def tag(number, data):
    out, key = bytearray(), number << 3 | 2
    for value in (key, len(data)):
        while value >= 0x80:
            out.append(value & 0x7F | 0x80)
            value >>= 7
        out.append(value)
    return bytes(out) + data


def merge(blocks, start):
    """One fontstack message for the declared stack: first font wins for each glyph id, ids ascending."""
    merged = {}
    for block in blocks:
        for gid, glyph in records(block, start).items():
            merged.setdefault(gid, glyph)
    body = tag(1, ','.join(STACK).encode()) + tag(2, f'{start}-{start+255}'.encode())
    body += b''.join(tag(3, merged[gid]) for gid in sorted(merged))
    return tag(1, body), len(merged)


def generate():
    started = time.monotonic()
    lock = json.loads((FONTS/'font-lock.json').read_text())
    pinned = {row['file']: row['sha256'] for row in lock['files']}
    for name in FILES:
        if sha((FONTS/name).read_bytes()) != pinned[name]:
            raise SystemExit(f'pinned font changed: {name}')
    run = datetime.datetime.now(datetime.UTC).strftime('%Y%m%dT%H%M%SZ')
    out = OUT/run
    out.mkdir(parents=True)
    name = f'maps-glyphs-{run.lower()}'
    subprocess.run(['docker', 'run', '--detach', '--rm', '--name', name, '--label', 'mapsservice.glyphs.owner='+name,
                    '--platform', 'linux/arm64', '--pull', 'never', '--read-only', '--cap-drop', 'ALL',
                    '--security-opt', 'no-new-privileges', '--memory', '384m', '--cpus', '1',
                    '--publish', f'127.0.0.1:{PORT}:3000',
                    '--mount', f'type=bind,src={FONTS},dst=/fonts,readonly', MARTIN, '--font', '/fonts'],
                   check=True, capture_output=True)
    try:
        deadline = time.monotonic() + 30
        while True:
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{PORT}/catalog', timeout=2).read()
                break
            except OSError:
                if time.monotonic() > deadline:
                    raise SystemExit('martin_unavailable')
                time.sleep(0.3)
        entries = {}
        for start in ranges():
            label = f'{start}-{start+255}'
            blocks = [urllib.request.urlopen(f'http://127.0.0.1:{PORT}/font/{urllib.parse.quote(font)}/{label}', timeout=30).read()
                      for font in STACK]
            data, glyphs = merge(blocks, start)
            (out/f'{label}.pbf').write_bytes(data)
            entries[label] = dict(sha256=sha(data), bytes=len(data), glyphs=glyphs)
    finally:
        subprocess.run(['docker', 'stop', '--time', '5', name], capture_output=True)
    document = dict(version=1, directory=str(out.relative_to(ROOT)), martin_image=MARTIN, fonts=[{'file': n, 'sha256': pinned[n]} for n in FILES],
                    stack=STACK, ranges=entries, generated_at_utc=run, elapsed_seconds=round(time.monotonic() - started, 2))
    LOCK.write_text(json.dumps(document, indent=2) + '\n')
    print(json.dumps({'ranges': len(entries), 'directory': document['directory'], 'lock': str(LOCK.relative_to(ROOT))}))


def available(lock=LOCK):
    """Whether the locked range files are on this machine (.tools is not in git; `generate` recreates them)."""
    return (ROOT/json.loads(Path(lock).read_text())['directory']).is_dir()


def load(lock=LOCK):
    """{range label: bytes} of every locked range, verified against its hash."""
    document = json.loads(Path(lock).read_text())
    directory = ROOT/document['directory']
    out = {}
    for label, entry in document['ranges'].items():
        data = (directory/f'{label}.pbf').read_bytes()
        if sha(data) != entry['sha256']:
            raise ValueError(f'glyph range {label} changed')
        out[label] = data
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('action', choices=['generate', 'check'])
    args = parser.parse_args()
    if args.action == 'generate':
        generate()
        return 0
    try:
        print(json.dumps({'ranges': len(load()), 'status': 'passed'}))
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({'status': 'failed', 'error_kind': type(error).__name__}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
