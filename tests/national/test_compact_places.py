"""The compact selector retains original named node points and finite scope."""
from pathlib import Path
import hashlib, importlib.util, tempfile, unittest, json

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('compact_places', ROOT/'scripts/national/compact_places.py')
compact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compact)

class CompactPlaces(unittest.TestCase):
    def test_original_named_nodes_only_and_finite_alias_address_fields(self):
        row = compact.selected(9007199254740993, 77.5, 12.9,
                               {'place': 'city', 'name': 'Original name', 'name:en': 'Source English',
                                'alt_name': 'Other;Original name;Other', 'addr:state': 'Source State',
                                'private:secret': 'excluded'})
        self.assertEqual(row, {'osm_id': '9007199254740993', 'name': 'Source English', 'place': 'city',
                              'lon': 77.5, 'lat': 12.9, 'aliases': ['Original name', 'Other'],
                              'address': {'addr:state': 'Source State'}})
        for identity, lon, lat, tags in [(0, 77, 13, {'place':'city','name':'A'}),
                (1, float('nan'), 13, {'place':'city','name':'A'}),
                (1, 77, 40, {'place':'city','name':'A'}),
                (1, 77, 13, {'place':'city','name':'bad\x00text'}),
                (1, 77, 13, {'place':'city','name':'a'*257}),
                (1, 77, 13, {'amenity':'cafe','name':'A'})]:
            self.assertIsNone(compact.selected(identity, lon, lat, tags))

    def test_native_filter_inventory_retains_points_and_hashes_exact_output_without_writing(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            source = root/'source.osm'
            source.write_text('<osm version="0.6"><node id="1" lat="12.9" lon="77.5"><tag k="place" v="city"/><tag k="name" v="Authored City"/></node><node id="2" lat="13" lon="77"><tag k="amenity" v="cafe"/><tag k="name" v="Cafe"/></node><way id="1"><nd ref="1"/><nd ref="2"/><tag k="place" v="city"/><tag k="name" v="Way must not turn into a point"/></way></osm>')
            before = source.read_bytes()
            inventory = compact.Inventory(hashlib.sha256(before).hexdigest())
            inventory.apply_file(str(source), locations=False, filters=[compact.osmium.filter.EntityFilter(compact.osmium.osm.NODE), compact.osmium.filter.KeyFilter('place')])
            expected = compact.encoded({'osm_id':'1','name':'Authored City','place':'city','lon':77.5,'lat':12.9,'aliases':[],'address':{}})
            self.assertEqual(inventory.count, 1)
            self.assertEqual(inventory.bytes, len(expected))
            self.assertEqual(inventory.digest.hexdigest(), hashlib.sha256(expected).hexdigest())
            self.assertEqual(source.read_bytes(), before)
            self.assertEqual(list(root.iterdir()), [source])
            link = root/'link.osm'; link.symlink_to(source)
            with self.assertRaisesRegex(ValueError, 'UNSAFE_SOURCE'):
                compact.regular(link)

    def test_review_pins_measured_inventory_and_rejects_budget_or_scope_expansion(self):
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw).resolve();inventory=root/'inventory.json'
            inventory.write_text(json.dumps({'selected_sha256':'b'*64}))
            review={'source_sha256':'a'*64,'inventory_sha256':compact.sha(inventory),'selected_sha256':'b'*64,
                    'scope':'local_named_settlement_points_only','maximum_output_bytes':256<<20,
                    'minimum_free_bytes':8<<30,'production_admitted':False,'approved':True}
            compact.prepare_review(review,inventory,'a'*64)
            for key,value in [('source_sha256','c'*64),('inventory_sha256','c'*64),('maximum_output_bytes',257<<20),('production_admitted',True),('approved',False),('approved',1),('production_admitted',0)]:
                with self.assertRaisesRegex(ValueError,'EXACT_COMPACT_REVIEW_REQUIRED'):
                    compact.prepare_review(dict(review,**{key:value}),inventory,'a'*64)

if __name__ == '__main__':
    unittest.main()
