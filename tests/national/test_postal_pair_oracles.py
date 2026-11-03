"""Independent tiny topology cases for the source-reference math, not India QA."""
from pathlib import Path
from decimal import Decimal
import copy
import hashlib
import json
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/sources'))
import postal_pair_oracles as oracle
import review_postal_validity as validity
import review_postal_overlaps as overlap_review
import compare_postal_product as product_review


def box(x,y,size=1):
    return {'type':'Polygon','coordinates':[[[x,y],[x+size,y],[x+size,y+size],[x,y+size],[x,y]]]}


class PostalPairMath(unittest.TestCase):
    def test_edge_length_matches_independent_wgs84_meridian_constant(self):
        a,b=box(0,0),box(1,0);before=copy.deepcopy((a,b))
        row=oracle.compare(a,b)
        self.assertEqual(row['relation'],'EDGE_NEIGHBOUR')
        self.assertAlmostEqual(row['shared_boundary_m'],110574.38855779878,places=6)
        self.assertAlmostEqual(row['independent_decimal_boundary_m'],110574.38855779878,places=6)
        self.assertEqual((a,b),before)

    def test_point_contact_and_disjoint_are_not_edge_neighbours(self):
        for b,want in [(box(1,1),'POINT_CONTACT'),(box(2,0),'DISJOINT')]:
            row=oracle.compare(box(0,0),b)
            self.assertEqual(row['relation'],want)
            self.assertFalse(row['default_neighbour']);self.assertEqual(row['shared_boundary_m'],0)

    def test_identical_containment_and_area_overlap_take_precedence(self):
        a=box(0,0,3)
        for b,want in [(box(0,0,3),'IDENTICAL'),(box(1,1),'CONTAINS'),(box(2,2,3),'OVERLAP_DEFECT')]:
            row=oracle.compare(a,b);self.assertEqual(row['relation'],want);self.assertFalse(row['default_neighbour'])
        self.assertEqual(oracle.compare(box(1,1),a)['relation'],'WITHIN')

    def test_hole_interiors_remain_separate_but_hole_boundary_can_be_shared(self):
        a=box(0,0,3);a['coordinates'].append([[1,1],[1,2],[2,2],[2,1],[1,1]])
        self.assertEqual(oracle.compare(a,box(1.2,1.2,.6))['relation'],'DISJOINT')
        row=oracle.compare(a,box(1,1))
        self.assertEqual(row['relation'],'EDGE_NEIGHBOUR');self.assertGreater(row['shared_boundary_m'],400000)

    def test_split_collinear_boundaries_use_exact_overlap_not_matching_segments_only(self):
        b=box(1,0);b['coordinates'][0].insert(-1,[1,Decimal('0.5')])
        a=box(0,0);row=oracle.compare(a,b);reverse=oracle.compare(b,a)
        self.assertEqual(row['relation'],'EDGE_NEIGHBOUR');self.assertEqual(row['raw_shared_pieces'],2)
        self.assertAlmostEqual(row['shared_boundary_m'],reverse['shared_boundary_m'],places=6)
        self.assertAlmostEqual(row['difference_m'],0,places=6)

    def test_invalid_polygon_is_reported_without_repair(self):
        bow={'type':'Polygon','coordinates':[[[0,0],[1,1],[1,0],[0,1],[0,0]]]}
        before=copy.deepcopy(bow);row=oracle.compare(bow,box(2,0))
        self.assertEqual(row['relation'],'INVALID_GEOMETRY');self.assertFalse(row['geometry_repaired'])
        self.assertEqual(bow,before)

    def test_multipart_and_original_decimal_coordinates_are_supported(self):
        a={'type':'MultiPolygon','coordinates':[box(0,0)['coordinates'],box(3,0)['coordinates']]}
        b=box(1,0);b['coordinates']=[[[Decimal(str(v)) for v in p] for p in r] for r in b['coordinates']]
        row=oracle.compare(a,b);self.assertEqual(row['relation'],'EDGE_NEIGHBOUR')
        self.assertEqual(row['decimal_places'],0)


class PostalIndexedValidity(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.source=Path(self.temp.name)/'original.geojson'

    def fixture(self, geometries):
        prefix=b'{"type":"FeatureCollection","crs":{"properties":{"name":"urn:ogc:def:crs:OGC:1.3:CRS84"}},"features":['
        data=prefix;rows=[]
        for i,geometry in enumerate(geometries):
            if i:data+=b','
            code=str(110001+i);raw=json.dumps(dict(type='Feature',properties={'Pincode':code},geometry=geometry)).encode()
            rows.append(dict(postal_code=code,offset=len(data),bytes=len(raw),feature_sha256=hashlib.sha256(raw).hexdigest()))
            data+=raw
        data+=b']}'
        self.source.write_bytes(data)
        return dict(version=1,scope='unadmitted_original_postal_feature_ranges',production_admitted=False,
                    source_sha256=hashlib.sha256(data).hexdigest(),source_bytes=len(data),rows=rows)

    def test_full_index_validity_is_readonly_and_invalid_source_is_not_repaired(self):
        bow={'type':'Polygon','coordinates':[[[0,0],[1,1],[1,0],[0,1],[0,0]]]}
        index=self.fixture([box(0,0),bow]);before=self.source.read_bytes()
        row=validity.review_index(self.source,index)
        self.assertEqual(row['features_checked'],2)
        self.assertEqual(row['geometry_counts'],{'VALID':1,'SELF_INTERSECTION':1})
        self.assertEqual(row['invalid_features'][0]['postal_code'],'110002')
        self.assertFalse(row['geometry_repaired']);self.assertEqual(self.source.read_bytes(),before)

    def test_missing_duplicate_or_changed_source_ranges_cannot_complete_inventory(self):
        for mutate,want in [(lambda x:x['rows'].pop(),'INDEX_INCOMPLETE_OR_OVERLAPPING'),
                            (lambda x:x['rows'][1].update(postal_code='110001'),'INDEX_CODE_INVALID'),
                            (lambda x:x['rows'][0].update(feature_sha256='0'*64),'FEATURE_CHANGED')]:
            index=self.fixture([box(0,0),box(1,0)]);mutate(index)
            with self.assertRaisesRegex(oracle.Refusal,want):validity.review_index(self.source,index)
        index=self.fixture([box(0,0)]);self.source.write_bytes(self.source.read_bytes()+b' ')
        with self.assertRaisesRegex(oracle.Refusal,'SOURCE_CHANGED'):validity.review_index(self.source,index)

    def test_unclosed_nonfinite_and_nonpolygon_source_are_finite_classifications(self):
        open_ring=box(0,0);open_ring['coordinates'][0].pop()
        self.assertEqual(validity.geometry_result(open_ring),'UNCLOSED_OR_SHORT_RING')
        for coordinate in [float('nan'),True,181]:
            geometry=box(0,0);geometry['coordinates'][0][1][0]=coordinate
            self.assertEqual(validity.geometry_result(geometry),'INVALID_COORDINATE')
        self.assertEqual(validity.geometry_result({'type':'Point','coordinates':[0,0]}),'POLYGON_REQUIRED')
        hole=box(0,0);hole['coordinates'].append(box(3,3)['coordinates'][0])
        self.assertEqual(validity.geometry_result(hole),'HOLE_OUTSIDE_SHELL')

    def test_cross_pin_edge_and_corner_contacts_are_not_interior_defects(self):
        for other in [box(1,0),box(1,1)]:
            index=self.fixture([box(0,0),other]);before=self.source.read_bytes()
            row=validity.review_index(self.source,index,cross_features=True)
            self.assertEqual(row['cross_features']['intersecting_pairs_checked'],1)
            self.assertEqual(row['cross_features']['interior_overlap_pairs'],0)
            self.assertEqual(self.source.read_bytes(),before)

    def test_cross_pin_overlap_containment_and_identity_are_preserved_defects(self):
        for geometries,want in [([box(0,0,2),box(1,1,2)],'AREA_OVERLAP'),
                                ([box(0,0,3),box(1,1)],'CONTAINMENT'),
                                ([box(0,0),box(0,0)],'IDENTICAL_GEOMETRY')]:
            index=self.fixture(geometries);row=validity.review_index(self.source,index,cross_features=True)
            self.assertEqual(row['cross_features']['interior_overlap_pairs'],1)
            self.assertEqual(row['cross_features']['overlaps'][0]['relation'],want)
            self.assertEqual(row['cross_features']['overlaps'][0]['intersection_coordinate_area_degrees2'],1)
            self.assertFalse(row['geometry_repaired'])

    def test_exact_decimal_witness_distinguishes_interior_boundary_holes_and_parts(self):
        a=box(0,0,3);a['coordinates'].append(box(1,1)['coordinates'][0])
        for point,want in [([.5,.5],'INSIDE'),([1.5,1.5],'OUTSIDE'),([1,1.5],'BOUNDARY'),
                           ([0,1],'BOUNDARY'),([4,1],'OUTSIDE')]:
            self.assertEqual(overlap_review.point_position(point,a),want)
        tiny={'type':'Polygon','coordinates':[[['0','0'],['0.000000000001','0'],
              ['0.000000000001','0.000000000001'],['0','0.000000000001'],['0','0']]]}
        self.assertEqual(overlap_review.point_position(['0.0000000000005','0.0000000000005'],tiny),'INSIDE')
        multi={'type':'MultiPolygon','coordinates':[box(0,0)['coordinates'],box(3,0)['coordinates']]}
        self.assertEqual(overlap_review.point_position([3.5,.5],multi),'INSIDE')

    def test_reverse_geometry_order_transposes_the_complete_topology_matrix(self):
        forward='2F2111212';reverse='212F11212'
        self.assertEqual(product_review.oriented_de9im(forward),forward)
        self.assertEqual(product_review.oriented_de9im(forward,True),reverse)
        self.assertEqual(product_review.oriented_de9im(reverse,True),forward)
        self.assertEqual(product_review.oriented_de9im('FF2F11212',True),'FF2F11212')
        for invalid in ['2F211121','2F21112122','TTTTTTTTT',None]:
            with self.assertRaisesRegex(ValueError,'INVALID_REFERENCE_TOPOLOGY'):
                product_review.oriented_de9im(invalid,True)


if __name__=='__main__':unittest.main()
