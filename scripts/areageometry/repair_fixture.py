#!/usr/bin/env python3
"""Authored bow-tie split and independent GeographicLib metrics, without GEOS."""
from pathlib import Path
import hashlib
import json
import sys
import geographiclib
from fixtures import metrics

ROOT = Path(__file__).resolve().parents[2]

def main():
    assert geographiclib.__version__ == '2.1'
    lower_left, upper_right = [77.6, 12.974], [77.606, 12.98]
    upper_left, lower_right = [77.6, 12.98], [77.606, 12.974]
    # The rational midpoint follows directly from the symmetric authored lines.
    middle = [77.603, 12.977]
    invalid = {'type':'Polygon','coordinates':[[lower_left,upper_right,upper_left,lower_right,lower_left]]}
    repaired = {'type':'MultiPolygon','coordinates':[[[lower_left,lower_right,middle,lower_left]],[[middle,upper_right,upper_left,middle]]]}
    valid = {'type':'Polygon','coordinates':[[lower_left,lower_right,upper_right,upper_left,lower_left]]}
    def document(geometry):
        d={'name':'Repair consent','attributes':{'decimal':'DECIMAL_TOKEN','false':False,'null':None,'zero':0},'geometry':geometry}
        return json.dumps(d,sort_keys=True,separators=(',',':')).replace('"DECIMAL_TOKEN"','0.12345678901234567890123456789')
    source=document(invalid)
    result={'scope':'Self-authored synthetic consent fixture; no source admission or India coverage.','oracle':'Authored planar triangle split plus Python GeographicLib 2.1 WGS84 metrics; independent of PostGIS/GEOS.','generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'metric_generator_sha256':hashlib.sha256((ROOT/'scripts/areageometry/fixtures.py').read_bytes()).hexdigest(),'input_document_json':source,'input_sha256':hashlib.sha256(source.encode()).hexdigest(),'valid_document_json':document(valid),'expected_geometry':repaired,'metrics':metrics(repaired),'tolerance':{'coordinate_degrees':1e-11,'area_absolute_m2':.002,'area_relative':1e-9,'perimeter_absolute_m':.00001}}
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    main()
