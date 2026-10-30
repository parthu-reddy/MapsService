#!/usr/bin/env python3
"""Independent original-TIFF oracle for adjacent z12 Bengaluru DEM/hillshade PNGs.

No production/source admission. The expected heights never read converted f32.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    started = time.monotonic()
    d = args.directory
    with (d / "original.tif").open("rb") as f:
        source_hash = hashlib.file_digest(f, "sha256").hexdigest()
    receipt = json.loads((d / "receipt.json").read_text())
    assert source_hash == receipt["sha256"]
    image = Image.open(d / "original.tif")
    assert image.mode == "F" and image.size == (3600, 3600)
    west, north = image.tag_v2[33922][3:5]
    step = image.tag_v2[33550][0]
    image.load()
    def point(gx, gy):
        lon = (gx+.5)/(256*4096)*360-180
        lat = math.degrees(math.atan(math.sinh(math.pi*(1-2*(gy+.5)/(256*4096)))))
        return lon, lat
    def height(lon, lat):
        px, py = (lon-west)/step, (north-lat)/step
        x, y = math.floor(px), math.floor(py)
        fx, fy = px-x, py-y
        assert 0 <= x < 3599 and 0 <= y < 3599
        values = [image.getpixel((x,y)), image.getpixel((x+1,y)), image.getpixel((x,y+1)), image.getpixel((x+1,y+1))]
        assert all(math.isfinite(h) and -10000 <= h <= 10000 for h in values)
        return values[0]*(1-fx)*(1-fy)+values[1]*fx*(1-fy)+values[2]*(1-fx)*fy+values[3]*fx*fy
    results = []
    for x in [2931, 2932]:
        heights = [[height(*point(x*256+col, 1900*256+row)) for col in range(-1,257)] for row in range(-1,257)]
        for kind in ["dem", "hillshade"]:
            folder = d / (kind+"-"+str(x))
            raw = (folder / "tile.png").read_bytes()
            proof = json.loads((folder / "receipt.json").read_text())
            assert hashlib.sha256(raw).hexdigest() == proof["png_sha256"]
            assert proof["metadata"]["height_model"] == "surface" and proof["metadata"]["synthetic"] is False and proof["source_admitted"] is False
            tile = Image.open(folder / "tile.png").convert("RGBA")
            assert tile.size == (256,256)
            maximum = 0.
            for row in range(256):
                _, lat = point(x*256, 1900*256+row)
                metres = 2*math.pi*6378137*math.cos(math.radians(lat))/(256*4096)
                for col in range(256):
                    red, green, blue, alpha = tile.getpixel((col,row))
                    assert alpha == 255
                    if kind == "dem":
                        actual = -10000+(red*65536+green*256+blue)/10
                        delta = abs(actual-heights[row+1][col+1])
                        assert delta <= .05000001, (x,row,col,delta)
                    else:
                        dx = (heights[row+1][col+2]-heights[row+1][col])/(2*metres)
                        dy = (heights[row][col+1]-heights[row+2][col+1])/(2*metres)
                        intensity = (-dx*(-.5)-dy*.5+math.sqrt(.5))/math.sqrt(1+dx*dx+dy*dy)
                        expected = math.floor(255*max(0,min(1,intensity))+.5)
                        delta = abs(red-expected)
                        assert red == green == blue and delta <= 1, (x,row,col,delta)
                    maximum = max(maximum,delta)
            results.append({"xyz":[12,x,1900],"kind":kind,"pixels_verified":65536,"maximum_error_m" if kind=="dem" else "maximum_intensity_byte_error":maximum,"png_sha256":proof["png_sha256"]})
    image.close()
    report={"status":"passed_original_tiff_pixel_oracles","source_sha256":source_hash,"results":results,"pixels_verified":262144,"scope":"Adjacent actual Bengaluru sample: point alignment, bilinear heights, RGB quantization and source-derived shading independently checked against original TIFF. No national/admitted/browser terrain or bridge road height claim.","elapsed_seconds":time.monotonic()-started,"production_ready":False}
    with args.output.open("x") as out:json.dump(report,out,indent=2);out.write("\n")
    print(json.dumps({"status":report["status"],"pixels":report["pixels_verified"],"elapsed_seconds":report["elapsed_seconds"]}))


if __name__ == "__main__":
    main()
