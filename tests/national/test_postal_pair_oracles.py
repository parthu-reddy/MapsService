"""Independent tiny topology cases for the source-reference math, not India QA."""
from pathlib import Path
from decimal import Decimal
import copy
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/sources'))
import postal_pair_oracles as oracle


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


if __name__=='__main__':unittest.main()
