#!/usr/bin/env python3
"""Read bounded headers/indexes; no full format semantic equivalence or import."""
from pathlib import Path
import datetime,hashlib,json,struct
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 receipt=ROOT/'evidence/P01/resource-intake/20261019T085724.151791Z/report.json';files={Path(r['name']).suffix:(ROOT/r['copied_object_uri']) for r in json.loads(receipt.read_text())['files']};run=ROOT/'evidence/P01/format-inspection'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 report={'scope':'Read-only format/header/index observations, not full national import or equivalence, rights/admission','formats':{},'errors':[],'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),receipt]}}
 try:
  shapes={}
  for ext in ['.shp','.shx']:
   with files[ext].open('rb') as f:h=f.read(100)
   code=struct.unpack_from('>I',h)[0];n=struct.unpack_from('>I',h,24)[0]*2;version,kind=struct.unpack_from('<II',h,28)
   assert code==9994 and version==1000 and kind==5 and n==files[ext].stat().st_size
   shapes[ext]={'bytes':n,'shape_type':kind,'version':version,'bounds':list(struct.unpack_from('<dddd',h,36))}
  count=(shapes['.shx']['bytes']-100)//8;assert count<=25000;parts=points=0;nulls=0
  with files['.shx'].open('rb') as ix,files['.shp'].open('rb') as shp:
   ix.seek(100)
   for i in range(count):
    offset,words=struct.unpack('>II',ix.read(8));offset*=2;length=words*2
    if offset<100 or offset+8+length>shapes['.shp']['bytes']:raise ValueError('SHP index out of bounds')
    shp.seek(offset);record,actual_words=struct.unpack('>II',shp.read(8));assert record==i+1 and actual_words==words
    raw=shp.read(min(44,length));kind=struct.unpack_from('<I',raw)[0]
    if kind==0:nulls+=1;continue
    assert kind==5 and len(raw)==44;nparts,npoints=struct.unpack_from('<II',raw,36);assert 44+4*nparts+16*npoints==length;parts+=nparts;points+=npoints
  report['formats']['shapefile']={'headers':shapes,'index_records':count,'record_header_checks':count,'ring_parts':parts,'coordinate_positions':points,'null_shapes':nulls,'geometry_validity':'not_checked_here'}
  with files['.dbf'].open('rb') as db:
   h=db.read(32);rows=struct.unpack_from('<I',h,4)[0];header_size,row_size=struct.unpack_from('<HH',h,8);assert header_size<=65535 and rows<=25000
   field_bytes=db.read(header_size-33);terminator=db.read(1);assert terminator==b'\r';fields=[]
   for pos in range(0,len(field_bytes),32):
    raw=field_bytes[pos:pos+32]
    if len(raw)!=32:raise ValueError('Malformed DBF descriptor')
    fields.append({'name':raw[:11].split(b'\0')[0].decode('ascii'),'type':chr(raw[11]),'length':raw[16]})
   assert sum(r['length'] for r in fields)+1==row_size and files['.dbf'].stat().st_size>=header_size+rows*row_size
   deleted=0
   for i in range(rows):db.seek(header_size+i*row_size);deleted+=db.read(1)==b'*'
  assert rows==count;report['formats']['dbf']={'rows':rows,'deleted_rows':deleted,'fields':fields,'row_bytes':row_size,'encoding_sidecar':files['.cpg'].read_text(),'prj_sidecar':files['.prj'].read_text(),'note':'Matching row counts and headers do not prove geometry/attribute parity with GeoJSON'}
  with files['.parquet'].open('rb') as f:
   start=f.read(4);f.seek(-8,2);tail=f.read(8)
  footer=struct.unpack('<I',tail[:4])[0];assert start==b'PAR1' and tail[4:]==b'PAR1' and 0<footer<files['.parquet'].stat().st_size-12
  report['formats']['parquet']={'magic_and_footer_length':'passed','footer_bytes':footer,'geoparquet_schema_crs_and_rows':'not_decoded_or_verified'}
  with files['.kml'].open('rb') as f:prefix=f.read(4096)
  assert b'<kml' in prefix;report['formats']['kml']={'kml_prefix':'present','full_xml_geometry_and_attribute_parity':'not_verified'}
  report['outcome']='bounded_format_inventory_completed'
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':report['errors']},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
