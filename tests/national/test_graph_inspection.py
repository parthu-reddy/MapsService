"""Authored native-layout diagnostics and actual independent tiny tile cross-check."""
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('graph_inspection', ROOT/'scripts/national/inspect_graph.py')
inspection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inspection)


class GraphInspection(unittest.TestCase):
    def test_authored_header_layout_and_corruption(self):
        raw = bytearray(272)
        raw[16:21] = b'3.9.1'
        struct.pack_into('<Q',raw,0,(7 << 3)|2)
        struct.pack_into('<Q',raw,40,3|(4 << 21))
        struct.pack_into('<I',raw,48,2)
        self.assertEqual(inspection.header(bytes(raw),576),(58,3,4,384))
        with self.assertRaisesRegex(inspection.Refusal,'INVALID_TILE_LAYOUT'):
            inspection.header(bytes(raw),575)
        raw[16:21] = b'4.0.0'
        with self.assertRaisesRegex(inspection.Refusal,'UNSUPPORTED_TILE_HEADER'):
            inspection.header(bytes(raw),576)

    def test_missing_tile_and_out_of_range_node_are_detected(self):
        raw = bytearray(144)
        struct.pack_into('<Q',raw,0,58|(1 << 25))
        struct.pack_into('<Q',raw,48,66|(1 << 25))
        struct.pack_into('<Q',raw,96,58|(3 << 25))
        self.assertEqual(inspection.references(bytes(raw),{58:3}),[(1,66|(1 << 25)),(2,58|(3 << 25))])
        with self.assertRaisesRegex(inspection.Refusal,'INVALID_EDGE_BLOCK'):
            inspection.references(bytes(raw)+b'x',{58:3})

    def test_pinned_actual_tiny_native_tile_header(self):
        # Existing sealed native graph has an empty local tile and two-node
        # level0 tile. No fixture reconstruction or native invocation is needed.
        base = ROOT/'evidence/P04/national-routing/20261029T003143.088100Z/native-routing-retry/routing-success/tiles'
        local = base/'2/000/592/870.gph'
        arterial = base/'0/002/314.gph'
        with local.open('rb') as file:
            actual = inspection.header(file.read(272),local.stat().st_size)
        self.assertEqual(actual[:3],((592870 << 3)|2,0,0))
        with arterial.open('rb') as file:
            actual = inspection.header(file.read(272),arterial.stat().st_size)
        self.assertEqual(actual[:3],(2314 << 3,2,2))

    def test_node_edge_spans_and_admin_bounds_are_independent(self):
        raw=bytearray(96)
        struct.pack_into('<Q',raw,8,0|(2 << 21))
        struct.pack_into('<Q',raw,40,2|(2 << 21))
        struct.pack_into('<Q',raw,72,3|(2 << 21)|(1 << 28))
        self.assertEqual(inspection.node_spans(bytes(raw),4,1),[(2,3,2,1)])
        self.assertEqual(inspection.node_spans(bytes(raw[:64]),4,1),[])


if __name__ == '__main__':
    unittest.main()
