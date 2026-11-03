#!/usr/bin/env python3
"""Bounded JSONL archive comparison; source-validity decisions remain unchanged."""
from pathlib import Path
import argparse,hashlib,json,subprocess,time,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run

def sha(path):
 with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()

def fingerprints(feature):
 if not isinstance(feature,dict)or feature.get('type')!='Feature':raise ValueError('INVALID_FEATURE')
 properties=feature['properties'];code=str(properties['Pincode'])
 if len(code)!=6 or not code.isascii()or not code.isdigit():raise ValueError('INVALID_PIN')
 canonical=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
 return code,dict(geometry=canonical(feature['geometry']),properties=canonical(properties),feature=canonical(feature))

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['archive','index','source','output']:p.add_argument('--'+name,type=Path,required=True)
 for name in ['archive','index','source']:p.add_argument('--'+name+'-sha256',required=True)
 a=p.parse_args();at=time.monotonic();out=a.output.absolute()
 if out!=out.resolve()or not out.is_relative_to(ROOT/'evidence')or out.exists():raise ValueError('UNSAFE_OUTPUT')
 out.mkdir(parents=True);report=dict(status='failed',operation='postal_archive_equivalence',stage='compare',run_id=out.name,errors=[],source_validity_followup_reopened=False)
 try:
  for name,limit in [('archive',20<<20),('source',128<<20),('index',16<<20)]:
   path=getattr(a,name).absolute()
   if path!=path.resolve()or not path.is_file()or path.stat().st_size>limit or sha(path)!=getattr(a,name+'_sha256'):raise ValueError('INPUT_CHANGED')
  index=json.loads(a.index.read_text());expected={};source_hash=hashlib.sha256()
  with a.source.open('rb')as stream:
   for row in index['rows']:
    stream.seek(row['offset']);raw=stream.read(row['bytes'])
    if hashlib.sha256(raw).hexdigest()!=row['feature_sha256']:raise ValueError('SOURCE_RANGE_CHANGED')
    code,finger=fingerprints(json.loads(raw));
    if code in expected:raise ValueError('DUPLICATE_SOURCE_PIN')
    expected[code]=finger
  listed=run(['/usr/bin/bsdtar','-tf',str(a.archive)],cwd=ROOT,timeout=10)
  member='Datagov_Pincode_Boundaries.geojsonl'
  if listed.returncode or listed.stdout.splitlines()!=[member]:raise ValueError('ARCHIVE_MEMBER_INVENTORY')
  # bsdtar extracts one named member to stdout; no archive pathname is written.
  child=subprocess.Popen(['/usr/bin/bsdtar','-xOf',str(a.archive),member],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  observed={};expanded=0;expanded_hash=hashlib.sha256()
  try:
   while True:
    line=child.stdout.readline((2<<20)+1)
    if not line:break
    expanded+=len(line);expanded_hash.update(line)
    if len(line)>2<<20 or expanded>128<<20 or time.monotonic()-at>90:raise ValueError('EXPANSION_BUDGET')
    code,finger=fingerprints(json.loads(line))
    if code in observed or len(observed)>=25000:raise ValueError('ARCHIVE_FEATURE_INVENTORY')
    observed[code]=finger
   if child.wait(timeout=5)!=0:raise ValueError('ARCHIVE_DECODE_FAILED')
  finally:
   if child.poll()is None:child.kill();child.wait(timeout=5)
  same_inventory=expected.keys()==observed.keys();differences={kind:sorted(code for code in expected.keys()&observed.keys()if expected[code][kind]!=observed[code][kind])for kind in ['geometry','properties','feature']}
  if sha(a.source)!=a.source_sha256 or sha(a.archive)!=a.archive_sha256:raise ValueError('INPUT_CHANGED')
  report.update(status='comparison_complete',source_features=len(expected),archive_features=len(observed),same_pin_inventory=same_inventory,
   missing_pins=sorted(expected.keys()-observed.keys()),extra_pins=sorted(observed.keys()-expected.keys()),
   difference_counts={k:len(v)for k,v in differences.items()},difference_pin_codes=differences,
   geometry_and_properties_identical=same_inventory and not differences['geometry']and not differences['properties'],
   feature_objects_identical=same_inventory and not differences['feature'],
   raw_serialization_identical=False,raw_serialization_note='Retained FeatureCollection GeoJSON and archive JSONL are different serializations; compare parsed geometry/properties separately.',
   archive_member=member,expanded_bytes=expanded,expanded_sha256=expanded_hash.hexdigest(),
   inputs_sha256={str(getattr(a,n)):getattr(a,n+'_sha256')for n in ['archive','source','index']},
   code_sha256=sha(Path(__file__)),application_source_selected_unchanged=True)
 except Exception as e:report['errors'].append(str(e)if isinstance(e,ValueError)else type(e).__name__)
 report['elapsed_seconds']=time.monotonic()-at;(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k not in ['difference_pin_codes','inputs_sha256']}));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
