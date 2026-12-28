// Read-only full MVT/SQLite QA. This source-engineering tool never publishes maps.
import {DatabaseSync} from 'node:sqlite';
import {open,readFile,writeFile,stat} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {gunzipSync} from 'node:zlib';
import assert from 'node:assert/strict';
import {parseOmissions,permittedLayer} from './omission_ledger.mjs';
const require=createRequire(new URL('../../experiments/P02/package.json',import.meta.url));
const {VectorTile}=require('@mapbox/vector-tile'),{PbfReader}=require('pbf');
const [directory,output,oracleFile]=process.argv.slice(2);
assert.ok(directory&&output&&process.argv.length<=5,'directory, new output and optional independent oracle are required');
const started=performance.now(),result=JSON.parse(await readFile(directory+'/build.json','utf8'));
assert.equal(result.status,'native_built_pending_cartographic_qa');assert.equal(result.production_admitted,false);assert.equal(result.activated,false);
const archive=directory+'/basemap.mbtiles',before=await stat(archive);assert.equal(before.size,result.archive_bytes);assert.ok(before.size<=12*2**30);
const hash=createHash('sha256'),file=await open(archive,'r');
try{for await(const chunk of file.createReadStream())hash.update(chunk);}finally{await file.close();}
assert.equal(hash.digest('hex'),result.archive_sha256);
const schema=JSON.parse(await readFile(new URL('../../pipelines/national-basemap/schema.v1.json',import.meta.url),'utf8'));
const oracle=oracleFile?JSON.parse(await readFile(oracleFile,'utf8')):null;
if(oracle?.source_sha256)assert.equal(oracle.source_sha256,result.source_sha256,'independent oracle source binding');
const expected=new Map((oracle?.features??[]).map(x=>[x.id,x])),observed=new Set(),layers={},zooms={};
const excluded=new Set(oracle?.excluded??[]);
let omissions=new Map();
if(result.geometry_rejections_sha256){
 const ledger=await readFile(directory+'/geometry-rejections.ndjson');assert.ok(ledger.length<=32*2**20);
 assert.equal(createHash('sha256').update(ledger).digest('hex'),result.geometry_rejections_sha256);
 omissions=parseOmissions(new TextDecoder('utf-8',{fatal:true}).decode(ledger));
 assert.equal(omissions.size,result.rejected_display_geometries);
 for(const [id,row]of omissions)if(row.version===1)excluded.add(id);
}
// A sorted fixed44-byte index lets the Go preview verify native tile responses
// without loading a national archive or millions of hashes into memory.
const indexPath=output+'.tile-index.bin',index=await open(indexPath,'wx',0o600),indexHash=createHash('sha256');
let indexBuffer=Buffer.alloc(44*1024),indexOffset=0;
async function flushIndex(){if(indexOffset){const b=indexBuffer.subarray(0,indexOffset);indexHash.update(b);let n=0;while(n<b.length)n+=(await index.write(b,n,b.length-n)).bytesWritten;indexOffset=0;}}
const startOf=(contract,props)=>{
 const starts=contract.minzoom_by_class,levels=contract.minzoom_by_admin_level;
 const start=starts?starts[props.class]:levels?levels[props.admin_level]:contract.minzoom;
 assert.ok(start!==undefined,'a class or level the schema does not list');return start;
};
const checkGeometry=feature=>assert.ok(feature.loadGeometry().every(part=>part.length&&part.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>=-128&&p.x<=4224&&p.y>=-128&&p.y<=4224)),'geometry/buffer bounds');
let tiles=0,features=0,maxRaw=0,maxDecoded=0,maxFeatures=0;
const db=new DatabaseSync(archive,{readOnly:true});
try{
 assert.equal(db.prepare('PRAGMA quick_check').get().quick_check,'ok');
 const metadata={};
 for(const row of db.prepare('SELECT name,value FROM metadata').iterate())metadata[row.name]=row.value;
 assert.match(metadata.attribution??'',/OpenStreetMap/);assert.match(metadata.attribution??'',/ODbL/);assert.equal(Number(metadata.maxzoom),14);
 for(const row of db.prepare('SELECT zoom_level z,tile_column x,tile_row tms,tile_data data FROM tiles ORDER BY zoom_level,tile_column,tile_row DESC').iterate()){
  const {z,x,tms}=row,y=2**z-1-tms,raw=Buffer.from(row.data);
  assert.ok(Number.isInteger(z)&&z>=0&&z<=14&&Number.isInteger(x)&&x>=0&&x<2**z&&Number.isInteger(y)&&y>=0&&y<2**z,'tile address');
  assert.ok(++tiles<=4_000_000&&raw.length<=8*2**20,'tile count/compressed bytes');
  const decoded=raw[0]===31&&raw[1]===139?gunzipSync(raw,{maxOutputLength:16*2**20}):raw;
  assert.ok(decoded.length<=16*2**20);maxRaw=Math.max(maxRaw,raw.length);maxDecoded=Math.max(maxDecoded,decoded.length);zooms[z]=(zooms[z]??0)+1;
  const tile=new VectorTile(new PbfReader(decoded));let count=0,seaHere=false;
  for(const [layerName,layer] of Object.entries(tile.layers)){
   const contract=schema.layers[layerName];assert.ok(contract,'unknown layer');assert.equal(layer.extent,4096);layers[layerName]=(layers[layerName]??0)+layer.length;
   for(let i=0;i<layer.length;i++){
    const feature=layer.feature(i),props=feature.properties;count++;features++;
    assert.ok(count<=200_000,'dense tile budget; no features are silently removed');
    assert.equal(feature.type,contract.geometry_type);assert.ok(z>=startOf(contract,props)&&z<=contract.maxzoom,'a feature below its first zoom');
    if(layerName==='water'&&props.class==='sea'){assert.deepEqual(Object.keys(props),['class']);assert.ok(!seaHere,'sea pieces of one tile are not merged');seaHere=true;checkGeometry(feature);continue;}
    assert.match(props.feature_ref,/^osm:(node|way|relation):[1-9][0-9]{0,18}$/);assert.equal(props.feature_ref,`osm:${props.osm_type}:${props.osm_id}`);
    assert.equal(typeof props.osm_id,'string');assert.ok(BigInt(props.osm_id)<=9223372036854775807n);
    assert.equal(typeof props.class,'string');checkGeometry(feature);
    assert.ok(!excluded.has(props.feature_ref),'quarantined source geometry must not enter any display layer');
    assert.ok(permittedLayer(omissions,props.feature_ref,layerName),'omitted representation or undeclared layer entered display');
    const wanted=expected.get(props.feature_ref);
    if(wanted&&layerName===wanted.layer&&z===wanted.zoom){
     assert.equal(props.name,wanted.name);
     if(wanted.location){
      assert.equal(feature.type,1);const geometry=feature.loadGeometry();assert.equal(geometry.length,1);assert.equal(geometry[0].length,1);
      const [lon,lat]=wanted.location,n=2**z;
      const expectedX=((lon+180)/360*n-x)*4096,expectedY=((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*n-y)*4096;
      assert.ok(Math.abs(geometry[0][0].x-expectedX)<=1.01&&Math.abs(geometry[0][0].y-expectedY)<=1.01,'independent source point within one MVT grid unit');
     }
     if(wanted.line_coordinates){
      assert.equal(feature.type,2);const geometry=feature.loadGeometry();assert.equal(geometry.length,1);
      assert.equal(geometry[0].length,wanted.line_coordinates.length);
      for(let j=0;j<wanted.line_coordinates.length;j++){
       const [lon,lat]=wanted.line_coordinates[j],n=2**z;
       const px=((lon+180)/360*n-x)*4096,py=((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*n-y)*4096;
       assert.ok(Math.abs(geometry[0][j].x-px)<=1.01&&Math.abs(geometry[0][j].y-py)<=1.01,'ordered original line within one MVT quantum');
      }
     }
     observed.add(wanted.id);
    }
   }
  }
  maxFeatures=Math.max(maxFeatures,count);
  indexBuffer.writeUInt32BE(z,indexOffset);indexBuffer.writeUInt32BE(x,indexOffset+4);indexBuffer.writeUInt32BE(y,indexOffset+8);createHash('sha256').update(decoded).digest().copy(indexBuffer,indexOffset+12);indexOffset+=44;if(indexOffset===indexBuffer.length)await flushIndex();
 }
 assert.ok(tiles>0&&features>0&&layers.roads>0);
 if(oracle){assert.equal(observed.size,expected.size);for(const id of expected.keys())assert.ok(observed.has(id));}
 const after=await stat(archive);assert.equal(after.size,before.size);assert.equal(after.ino,before.ino);assert.equal(after.mtimeMs,before.mtimeMs);
 await flushIndex();await index.sync();
 const report={status:'passed_native_archive_semantics',scope:oracle?(oracle.scope??'Full archive decode and authored independent source-ID/name/layer oracles. Tiny synthetic scope; no India admission.'):'Full archive decode and structural/type/geometry/resource QA only. Does not prove complete India geography, positional quality, canonical data, routing/search, coastline or political boundary acceptance.',archive_sha256:result.archive_sha256,source_sha256:result.source_sha256,rejected_display_geometries:result.rejected_display_geometries??0,geometry_rejections_sha256:result.geometry_rejections_sha256??null,tile_index_sha256:indexHash.digest('hex'),tile_index_bytes:tiles*44,tile_index_format:'zxy-be32-sha256-44-v1',tiles,features,layers,zooms,max_compressed_tile_bytes:maxRaw,max_decoded_tile_bytes:maxDecoded,max_tile_features:maxFeatures,independent_oracles:[...observed],independent_position_oracles:[...expected.values()].filter(x=>x.location).map(x=>x.id),independent_exclusions:oracle?[...excluded]:[],layer_omissions:[...omissions].filter(([,r])=>r.version===2).map(([id,r])=>({feature_ref:id,rejected_layers:[...r.rejected],preserved_layers:[...r.preserved]})),metadata,elapsed_seconds:(performance.now()-started)/1000,production_ready:false,activated:false};
 await writeFile(output,JSON.stringify(report,null,2)+'\n',{flag:'wx'});process.stdout.write(JSON.stringify({status:report.status,tiles,features,elapsed_seconds:report.elapsed_seconds})+'\n');
}finally{db.close();await index.close();}
