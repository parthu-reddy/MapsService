#!/usr/bin/env python3
"""Bounded, explicit WGS84 Float32 point COG conversion; no source admission.

Uses the already installed pinned Pillow, never downloads or installs packages.
Metadata is an explicit reviewed engineering input, not inferred from TIFF names.
Retains original source and failed new output directories.
"""
import argparse
import array
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time
import uuid


LIMIT = 64 * 1024 * 1024
MEMORY = 256 * 1024 * 1024


def memory_check():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    if peak > MEMORY:
        raise ValueError("CONVERSION_MEMORY_BUDGET")
    return peak


def digest(file):
    h = hashlib.sha256()
    file.seek(0)
    for block in iter(lambda: file.read(65536), b""):
        h.update(block)
    return h.hexdigest()


def convert(source, expected, metadata, output):
    import PIL
    from PIL import Image
    if PIL.__version__ != "12.3.0":
        raise ValueError("PINNED_PILLOW_REQUIRED")
    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
        raise ValueError("INVALID_SOURCE_HASH")
    required = {"dem_release", "source", "source_date", "vertical_datum", "attribution", "height_model", "resolution_m", "native_maxzoom", "synthetic"}
    if set(metadata) != required or metadata["dem_release"] != "" or metadata["height_model"] != "surface" or metadata["synthetic"] is not False:
        raise ValueError("INVALID_METADATA")
    source = Path(source).absolute()
    output = Path(output).absolute()
    if source.resolve() != source or output.parent.resolve() != output.parent:
        raise ValueError("CANONICAL_PATH_REQUIRED")
    with os.fdopen(os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as file:
        before = os.fstat(file.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= LIMIT or digest(file) != expected:
            raise ValueError("SOURCE_VERIFICATION_FAILED")
        file.seek(0)
        with Image.open(file) as image:
            rows, columns = image.height, image.width
            if image.format != "TIFF" or image.mode != "F" or not (2 <= rows <= 4096 and 2 <= columns <= 4096) or rows * columns * 4 > LIMIT:
                raise ValueError("UNSUPPORTED_RASTER")
            tags = image.tag_v2
            keys = tags.get(34735, ())
            if len(keys) < 4 or tuple(keys[:3]) != (1, 1, 0) or len(keys) != 4 + 4 * keys[3]:
                raise ValueError("INVALID_GEOKEYS")
            geo = {}
            for at in range(4, len(keys), 4):
                key, location, count, value = keys[at:at+4]
                if key in geo:
                    raise ValueError("DUPLICATE_GEOKEY")
                geo[key] = (location, count, value)
            if geo.get(1024) != (0, 1, 2) or geo.get(1025) != (0, 1, 2) or geo.get(2048) != (0, 1, 4326) or geo.get(2054) != (0, 1, 9102) or 34264 in tags:
                raise ValueError("WGS84_PIXEL_IS_POINT_REQUIRED")
            scale, tie = tags.get(33550, ()), tags.get(33922, ())
            if len(scale) != 3 or len(tie) != 6 or tuple(tie[:3]) != (0, 0, 0) or scale[0] != scale[1] or scale[2] != 0 or not all(math.isfinite(x) for x in (*scale, *tie)):
                raise ValueError("UNSUPPORTED_TRANSFORM")
            step, west, north = scale[0], tie[3], tie[4]
            if not 0 < step <= 1 or west < -180 or west + (columns-1)*step > 180 or north > 90 or north - (rows-1)*step < -90:
                raise ValueError("INVALID_GRID_BOUNDS")
            nodata = tags.get(42113)
            sentinel = float(str(nodata).rstrip("\x00")) if nodata is not None else None
            output.mkdir(mode=0o700)
            image.load()
            memory_check()
            h = hashlib.sha256()
            voids, minimum, maximum = 0, math.inf, -math.inf
            with (output / "raster.f32").open("xb") as target:
                for row in range(rows):
                    memory_check()
                    with image.crop((0, row, columns, row+1)) as line:
                        values = array.array("f", line.get_flattened_data())
                    for i, value in enumerate(values):
                        if not math.isfinite(value) or sentinel is not None and (value == sentinel or math.isnan(sentinel) and math.isnan(value)):
                            values[i] = math.nan
                            voids += 1
                        elif value < -10000 or value > 10000:
                            raise ValueError("UNDECLARED_HEIGHT_SENTINEL_OR_RANGE")
                        else:
                            minimum, maximum = min(minimum, value), max(maximum, value)
                    if sys.byteorder != "little":
                        values.byteswap()
                    raw = values.tobytes()
                    h.update(raw)
                    target.write(raw)
                target.flush()
                os.fsync(target.fileno())
        after = os.fstat(file.fileno())
        path = source.lstat()
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) or not stat.S_ISREG(path.st_mode) or (path.st_dev, path.st_ino) != (before.st_dev, before.st_ino) or digest(file) != expected:
            raise ValueError("SOURCE_CHANGED")
    manifest = {"version": "wgs84-north-first-f32le-v1", "original_source_sha256": expected, "data_sha256": h.hexdigest(), "rows": rows, "columns": columns, "west_sample_longitude": west, "north_sample_latitude": north, "sample_step_degrees": step, "metadata": metadata}
    raw = (json.dumps(manifest, indent=2, allow_nan=False) + "\n").encode()
    (output / "manifest.json").write_bytes(raw)
    receipt = {"status": "converted_not_admitted", "source_sha256": expected, "manifest_sha256": hashlib.sha256(raw).hexdigest(), "data_sha256": h.hexdigest(), "bytes": rows*columns*4, "pillow_version": PIL.__version__, "sample_interpretation": "WGS84 PixelIsPoint; tiepoint is first sample; north-first rows", "nodata_declaration": "not_declared" if nodata is None else "declared_in_tiff", "void_samples": voids, "minimum_m": minimum if math.isfinite(minimum) else None, "maximum_m": maximum if math.isfinite(maximum) else None, "source_admitted": False, "production_ready": False}
    (output / "conversion-receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    return receipt


def main():
    started, run_id, stage = time.monotonic(), uuid.uuid4().hex, "arguments"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--source-sha256", required=True)
    parser.add_argument("--metadata", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    def timeout(*_):
        raise TimeoutError("CONVERSION_DEADLINE")
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(90)
    try:
        # macOS may reject RLIMIT_DATA/AS despite reporting an infinite limit.
        # Fail on measured peak at native load and every output row. This is a
        # measured allocation bound, not a physical memory reservation.
        try:
            resource.setrlimit(resource.RLIMIT_DATA, (MEMORY, MEMORY))
            memory_mode = "RLIMIT_DATA_and_measured_peak"
        except (ValueError, OSError):
            memory_mode = "measured_peak_after_load_and_each_row; no_OS_reservation"
        stage = "conversion"
        path = Path(args.metadata)
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 65536:
            raise ValueError("INVALID_METADATA_FILE")
        def unique(pairs):
            out = {}
            for k, v in pairs:
                if k in out:
                    raise ValueError("DUPLICATE_METADATA_KEY")
                out[k] = v
            return out
        metadata = json.loads(path.read_text(), object_pairs_hook=unique)
        receipt = convert(args.source, args.source_sha256, metadata, args.output)
        receipt.update({"run_id": run_id, "elapsed_seconds": time.monotonic()-started, "peak_rss_bytes": memory_check(), "memory_budget_bytes": MEMORY, "memory_enforcement": memory_mode, "deadline_seconds": 90})
        (Path(args.output) / "conversion-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps(receipt))
        print(json.dumps({"operation": "terrain_cog_conversion", "stage": "complete", "run_id": run_id, "elapsed_seconds": receipt["elapsed_seconds"], "error_kind": "none"}), file=sys.stderr)
        return 0
    except Exception as error:
        code = str(error) if isinstance(error, (ValueError, TimeoutError)) and str(error).replace("_", "").isupper() else "CONVERSION_FAILED_RETAINED"
        print(json.dumps({"operation": "terrain_cog_conversion", "stage": stage, "run_id": run_id, "elapsed_seconds": time.monotonic()-started, "error_kind": code}), file=sys.stderr)
        return 1
    finally:
        signal.alarm(0)


if __name__ == "__main__":
    raise SystemExit(main())
