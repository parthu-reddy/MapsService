"""Distinct COG layout/void/refusal contracts; run with pinned Pillow12.3.0."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image, TiffImagePlugin

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("terrain_converter", ROOT / "scripts/terrain/convert_cog.py")
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)


class Conversion(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name).resolve()
        self.source = self.directory / "source.tif"
        self.metadata = {"dem_release": "", "source": "owned fixture", "source_date": "2026-10-28", "vertical_datum": "owned", "attribution": "Owned", "height_model": "surface", "resolution_m": 30, "native_maxzoom": 14, "synthetic": False}

    def fixture(self, values, point=True, nodata=None):
        image = Image.new("F", (2, 2))
        image.putdata(values)
        tags = TiffImagePlugin.ImageFileDirectory_v2()
        tags[33550] = (.25, .25, 0.)
        tags[33922] = (0., 0., 0., 77., 13., 0.)
        tags[34735] = (1, 1, 0, 4, 1024, 0, 1, 2, 1025, 0, 1, 2 if point else 1, 2048, 0, 1, 4326, 2054, 0, 1, 9102)
        if nodata is not None:
            tags[42113] = str(nodata)
        image.save(self.source, tiffinfo=tags, compression="raw")
        image.close()
        return hashlib.sha256(self.source.read_bytes()).hexdigest()

    def test_independent_float_layout_and_point_centres(self):
        expected = self.fixture([100, 200, -1, 0])
        out = self.directory / "output"
        receipt = converter.convert(self.source, expected, self.metadata, out)
        self.assertEqual((out / "raster.f32").read_bytes(), struct.pack("<4f", 100, 200, -1, 0))
        manifest = json.loads((out / "manifest.json").read_text())
        self.assertEqual((manifest["west_sample_longitude"], manifest["north_sample_latitude"], manifest["sample_step_degrees"]), (77, 13, .25))
        self.assertEqual(receipt["void_samples"], 0)
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(), expected)
        with self.assertRaises(FileExistsError):
            converter.convert(self.source, expected, self.metadata, out)

    def test_declared_void_never_replaces_valid_zero(self):
        expected = self.fixture([0, -32768, math.nan, 20], nodata=-32768)
        out = self.directory / "output"
        receipt = converter.convert(self.source, expected, self.metadata, out)
        values = struct.unpack("<4f", (out / "raster.f32").read_bytes())
        self.assertEqual(values[0], 0)
        self.assertTrue(math.isnan(values[1]) and math.isnan(values[2]))
        self.assertEqual(values[3], 20)
        self.assertEqual(receipt["void_samples"], 2)

    def test_hash_transform_and_undeclared_sentinel_refuse(self):
        expected = self.fixture([0, 1, 2, 3], point=False)
        with self.assertRaisesRegex(ValueError, "WGS84_PIXEL_IS_POINT_REQUIRED"):
            converter.convert(self.source, expected, self.metadata, self.directory / "area")
        self.assertFalse((self.directory / "area").exists())
        expected = self.fixture([0, 1, 2, -32768])
        with self.assertRaisesRegex(ValueError, "SOURCE_VERIFICATION_FAILED"):
            converter.convert(self.source, "a"*64, self.metadata, self.directory / "bad_hash")
        with self.assertRaisesRegex(ValueError, "UNDECLARED_HEIGHT_SENTINEL_OR_RANGE"):
            converter.convert(self.source, expected, self.metadata, self.directory / "range")
        self.assertFalse((self.directory / "range/manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
