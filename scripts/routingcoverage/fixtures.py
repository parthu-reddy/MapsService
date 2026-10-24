"""Hand-authored geometry and disconnected network; no actual geographic claims."""
import copy,json,xml.etree.ElementTree as ET
from pathlib import Path

def rect(a,b,c,d):return [[a,b],[c,b],[c,d],[a,d],[a,b]]
def coverage_variants():
 outer=rect(77.59,12.969,77.61,12.981)
 # Gap lies between route vertices, so a vertex-only test would incorrectly pass.
 hole=rect(77.594,12.9699,77.596,12.9701)
 shapes={
 'broad':[[outer],[rect(77.59,13.069,77.61,13.081)]],
 'hole':[[outer,hole]],
 'edge':[[rect(77.592,12.97,77.608,12.98)]],
 'snap':[[rect(77.59,12.9701,77.61,12.9703)]],
 'gap':[[rect(77.59,12.969,77.594,12.981)],[rect(77.596,12.969,77.61,12.981)]],
 'touching':[[rect(77.59,12.969,77.6,12.981)],[rect(77.6,12.969,77.61,12.981)]],
 'water':[[rect(77.59,12.969,77.61,13.081)]],
 }
 out={}
 for name,coords in shapes.items():
  features=[]
  for i,polygon in enumerate(coords):
   features.append(dict(type='Feature',properties=dict(region_id='owned-'+str(i),country_iso='IN',purpose='product_supported'),geometry=dict(type='Polygon',coordinates=polygon)))
  features.append(dict(type='Feature',properties=dict(region_id='political-only',country_iso='IN',purpose='political_display'),geometry=dict(type='Polygon',coordinates=[rect(77.58,12.96,77.62,13.09)])))
  out[name]=dict(type='FeatureCollection',features=features)
 return out

def disconnected_xml(source):
 tree=ET.fromstring(source);translated=ET.fromstring(source)
 for element in list(translated):
  if element.tag not in ['node','way']:continue
  element.attrib['id']=str(int(element.attrib['id'])+1000)
  if element.tag=='node':element.attrib['lat']=str(round(float(element.attrib['lat'])+.1,6))
  for child in element:
   if child.tag=='nd':child.attrib['ref']=str(int(child.attrib['ref'])+1000)
  tree.append(copy.deepcopy(element))
 return ET.tostring(tree,encoding='utf-8',xml_declaration=True)
