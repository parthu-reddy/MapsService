#!/usr/bin/env python3
"""Check/preserve the supplied dated PBFs; never import/build/activate them."""
from pathlib import Path
import datetime,hashlib,io,json,re,shutil,subprocess,sys,urllib.request
import osmium
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest
UPLOADS=ROOT/'phased-plan/01_PlanningAndFeasibility/OG02_SourceFeasibilityAndRights/HumanResponsibility/resources'
REGIONS=['india','central-zone','eastern-zone','north-eastern-zone','northern-zone','southern-zone','western-zone']

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while block:=f.read(1024*1024):h.update(block)
 return h.hexdigest()

def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P01/osm-extract-receipt'/rid;run.mkdir(parents=True)
 files=[UPLOADS/(region+'-261018.osm.pbf') for region in REGIONS];sizes=[p.stat().st_size for p in files];total=sum(sizes);usage=shutil.disk_usage(ROOT)
 report={'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Raw byte receipt, upstream checksum comparison, header-only PBF inspection and immutable preservation; no object scan/import/build, boundary conformance or production source admission','resource_budget':{'max_per_file_bytes':2_000_000_000,'max_total_original_bytes':4_000_000_000,'new_original_bytes':total,'disk_free_before_bytes':usage.free,'minimum_free_after_copy_bytes':20_000_000_000,'io_chunk_bytes':1024*1024,'intake_budget_review':'Seven known uploads fit the explicit raw-copy budget with at least 20 GB disk reserve; this is not an importer/graph/tile budget.'},'files':[],'errors':[],'production_admitted':False,'metadata_requests':[]}
 def fetch(name,url,limit):
  row={'url':url,'method':'GET','max_bytes':limit};report['metadata_requests'].append(row)
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MapsService-local-source-receipt/1.0'}),timeout=15) as response:
    body=response.read(limit+1)
    if len(body)>limit:raise ValueError('Metadata response exceeds cap')
    target=run/name;target.write_bytes(body);row.update(status=response.status,snapshot=name,bytes=len(body),sha256=hashlib.sha256(body).hexdigest());return body
  except Exception as exc:row['error']=type(exc).__name__+': '+str(exc);return None
 try:
  if total>4_000_000_000 or any(n<=0 or n>2_000_000_000 for n in sizes) or usage.free-total<20_000_000_000:raise ValueError('Explicit raw-copy budget not satisfied')
  terms=fetch('osm-copyright.html','https://www.openstreetmap.org/copyright',2_000_000)
  for region,p,size in zip(REGIONS,files,sizes):
   if p.is_symlink():raise ValueError('Symlink upload not accepted')
   source_url='https://download.geofabrik.de/asia/'+('' if region=='india' else 'india/')+p.name
   row={'filename':p.name,'upload_path':str(p.relative_to(ROOT)),'bytes':size,'source_url_candidate':source_url,'publisher_match':'pending','object_inventory':'not_scanned','boundary_geometry_completeness':'not_verified'};report['files'].append(row)
   sha256=hashlib.sha256();md5=hashlib.md5(usedforsecurity=False)
   with p.open('rb') as stream:
    while block:=stream.read(1024*1024):sha256.update(block);md5.update(block)
   row.update(sha256=sha256.hexdigest(),md5=md5.hexdigest())
   reader=osmium.io.Reader(str(p),osmium.osm.NOTHING)
   try:
    h=reader.header();row['pbf_header']={'generator':h.get('generator'),'osmosis_replication_timestamp':h.get('osmosis_replication_timestamp'),'osmosis_replication_sequence_number':h.get('osmosis_replication_sequence_number'),'osmosis_replication_base_url':h.get('osmosis_replication_base_url'),'bbox_as_declared':str(h.box()),'multiple_object_versions':h.has_multiple_object_versions}
   finally:reader.close()
   checksum=fetch(p.name+'.md5',source_url+'.md5',4096)
   if checksum is not None:
    match=re.fullmatch(rb'([a-fA-F0-9]{32})\s+\*?([^\r\n]+)\s*',checksum.strip())
    if match is None:row['publisher_match']='unverified_invalid_sidecar'
    elif match.group(2).decode()!=p.name:row['publisher_match']='unverified_sidecar_filename_mismatch'
    else:row['published_md5']=match.group(1).decode().lower();row['publisher_match']='matched_published_md5' if row['published_md5']==row['md5'] else 'MISMATCH'
   else:row['publisher_match']='unverified_sidecar_unavailable'
   if row['publisher_match']=='MISMATCH':report['errors'].append(p.name+' differs from current publisher checksum; no candidate intake');continue
   matched=row['publisher_match']=='matched_published_md5'
   spec={'source_id':'geofabrik-'+region+'-261018-user-upload','publisher':'OpenStreetMap contributors; Geofabrik extract' if matched else None,'resource_id':p.name if matched else None,'origin_url':source_url if matched else None,'resolved_download_url':source_url if matched else None,'published_at':None,'source_effective_at':row['pbf_header']['osmosis_replication_timestamp'] or None,'country_iso':'IN','crs_declared':'OSM PBF longitude/latitude','data_roles':['osm_extract_candidate','roads','buildings','poi','administrative_boundary_candidate'],'source_label':'community_osm_geofabrik' if matched else 'user_supplied_unverified_publisher_origin','synthetic':False,'intended_use':'commercial_and_public_map_candidate_pending_review','expected_sha256':row['sha256']}
   with p.open('rb') as stream:manifest,mp=ingest(ROOT,spec,stream,max_bytes=2_000_000_000,expected_bytes=size,terms=io.BytesIO(terms) if terms else None)
   dest=ROOT/manifest['original_object_uri'];row.update(manifest=str(mp.relative_to(ROOT)),copied_object_uri=manifest['original_object_uri'],copy_sha256=sha(dest),copy_verified=sha(dest)==row['sha256'],production_admitted=manifest['production_admitted'])
   if not row['copy_verified']:raise ValueError('Immutable copy verification failed')
   print(json.dumps({'filename':p.name,'bytes':size,'publisher_match':row['publisher_match'],'header_timestamp':row['pbf_header']['osmosis_replication_timestamp'],'copy_verified':row['copy_verified']}),flush=True)
  report['outcome']='received_and_preserved_not_admitted' if not report['errors'] else 'completed_with_findings'
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 report['disk_free_after_bytes']=shutil.disk_usage(ROOT).free;report['inputs_sha256']={str(q.relative_to(ROOT)):sha(q) for q in [Path(__file__),ROOT/'tools/source_intake.py',ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock']};report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'outcome':report['outcome'],'evidence':str(run.relative_to(ROOT)),'total_new_bytes':total,'errors':report['errors']},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())
