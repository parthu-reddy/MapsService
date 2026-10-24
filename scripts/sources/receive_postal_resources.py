#!/usr/bin/env python3
"""Preserve this receipt's exact supplied bytes; publisher authority stays pending."""
from pathlib import Path
import datetime,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest,put_stream
receipt_path=ROOT/'evidence/P01/resource-receipts/20261019T084822.369267Z/receipt.json'
receipt=json.loads(receipt_path.read_text());rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
run=ROOT/'evidence/P01/resource-intake'/rid;run.mkdir(parents=True)
report={'at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'User-supplied candidate bytes as received; original record_kind means unmodified acquisition, not authenticated publisher original','receipt_sha256':hashlib.sha256(receipt_path.read_bytes()).hexdigest(),'files':[],'errors':[],'production_admitted':False}
try:
 for i,row in enumerate(receipt['files']):
  path=ROOT/row['path'];path.resolve().relative_to(ROOT)
  if path.is_symlink() or not path.is_file():raise ValueError('Only existing regular uploads accepted')
  with path.open('rb') as stream:
   stored=put_stream(ROOT,stream,max_bytes=100_000_000,expected_bytes=row['bytes'],expected_sha256=row['sha256'])
  copied=ROOT/stored['object_uri'];copyhash=hashlib.sha256(copied.read_bytes()).hexdigest()
  if copyhash!=row['sha256']:raise ValueError('Copy verification failed')
  result={**row,'copied_object_uri':stored['object_uri'],'copy_sha256':copyhash,'copy_verified':True,'role':'supporting_format_or_screenshot_unverified'}
  if path.suffix=='.geojson':
   spec={'source_id':'user-postal-boundary-'+('original-filename' if path.name.startswith('All_India') else 'bharatlas-filename'),'publisher':None,'resource_id':None,'origin_url':None,'resolved_download_url':None,'published_at':None,'source_effective_at':None,'country_iso':'IN','data_roles':['postal_boundary_candidate','development_sample'],'source_label':'user_supplied_unverified_publisher_origin','synthetic':False,'crs_declared':'urn:ogc:def:crs:OGC:1.3:CRS84 (embedded GeoJSON member)' if path.name.startswith('All_India') else None,'intended_use':'commercial_and_public_deployment_pending_source_review','expected_sha256':row['sha256']}
   with path.open('rb') as stream:manifest,mp=ingest(ROOT,spec,stream,max_bytes=100_000_000,expected_bytes=row['bytes'])
   result.update(manifest=str(mp.relative_to(ROOT)),role='postal_boundary_candidate_not_admitted')
  report['files'].append(result)
 report['outcome']='preserved_and_hash_verified_not_admitted'
except Exception as exc:report['outcome']='failed';report['errors'].append(type(exc).__name__+': '+str(exc))
report['inputs_sha256']={str(Path(__file__).relative_to(ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'files_copied':len(report['files']),'errors':report['errors']},indent=2));raise SystemExit(bool(report['errors']))
