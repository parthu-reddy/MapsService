// Six bounded reference windows; candidate IDs only, never expected geometry.
// No country completeness, surveyed classification or source admission claim.
import {DatabaseSync} from 'node:sqlite';
import {readFile,open,writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../experiments/P02/package.json',import.meta.url));
const {VectorTile}=require('@mapbox/vector-tile'),{PbfReader}=require('pbf');
const [build,indexPath,output]=process.argv.slice(2);assert.equal(process.argv.length,5);
const receipt=JSON.parse(await readFile(build+'/build.json','utf8'));
assert.equal(receipt.status,'native_built_pending_cartographic_qa');
const index=await open(indexPath,'r');
const bytes=(await index.stat()).size;assert.equal(bytes%44,0);
async function expected(z,x,y){
 let lo=0,hi=bytes/44;const row=Buffer.alloc(44);
 while(lo<hi){const mid=Math.floor((lo+hi)/2);await index.read(row,0,44,mid*44);const a=[row.readUInt32BE(0),row.readUInt32BE(4),row.readUInt32BE(8)];const diff=a[0]-z||a[1]-x||a[2]-y;if(diff<0)lo=mid+1;else hi=mid;}
 assert.ok(lo<bytes/44);await index.read(row,0,44,lo*44);assert.deepEqual([row.readUInt32BE(0),row.readUInt32BE(4),row.readUInt32BE(8)],[z,x,y]);return row.subarray(12).toString('hex');
}
const regions={metro:[77.20,28.62],rural:[75.225,26.625],mountain:[77.19,32.24],coast:[76.25,9.965],island:[92.739,11.667],border:[74.61,31.60]};
const rows=[],tiles=[];const db=new DatabaseSync(build+'/basemap.mbtiles',{readOnly:true});
try{
 for(const [region,[lon,lat]] of Object.entries(regions)){
  const z=14,n=2**z,x=Math.floor((lon+180)/360*n),y=Math.floor((1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*n);
  const ids=new Set();
  for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++){
  const tx=x+dx,ty=y+dy;
  const entry=db.prepare('SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?').get(z,tx,n-1-ty);
  if(!entry)continue;
  const raw=Buffer.from(db.prepare('SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?').get(z,tx,n-1-ty).tile_data);
  assert.ok(raw.length<8*2**20);const data=raw[0]===31&&raw[1]===139?gunzipSync(raw,{maxOutputLength:16*2**20}):raw;
  const hash=createHash('sha256').update(data).digest('hex');assert.equal(hash,await expected(z,tx,ty));
  const layer=new VectorTile(new PbfReader(data)).layers.roads;if(!layer)continue;
  tiles.push({region,z,x:tx,y:ty,decoded_sha256:hash});
  for(let i=0;i<layer.length;i++){const props=layer.feature(i).properties;if(['residential','unclassified','service','tertiary','secondary'].includes(props.class)&&props.osm_type==='way'&&/^[1-9][0-9]{0,18}$/.test(props.osm_id))ids.add(props.osm_id);}
  }
  const selected=[...ids].sort((a,b)=>BigInt(a)<BigInt(b)?-1:1).slice(0,64);assert.ok(selected.length>0);
  rows.push({region,centre:[lon,lat],way_ids:selected});
 }
 const result={schema_version:1,scope:'stratified_candidate_ids_only_original_source_required',source_sha256:receipt.source_sha256,archive_sha256:receipt.archive_sha256,regions:rows,tiles};
 await writeFile(output,JSON.stringify(result,null,2)+'\n',{flag:'wx'});process.stdout.write(JSON.stringify({status:'candidate_ids_selected',regions:rows.length,ways:rows.reduce((n,r)=>n+r.way_ids.length,0)})+'\n');
}finally{db.close();await index.close();}
