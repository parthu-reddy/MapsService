// Independent archive decoding, using the existing locked P02 decoder packages.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import assert from 'node:assert/strict';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';

const [reportPath,checkpointPath,output,addressPath]=process.argv.slice(2);
const build=JSON.parse(readFileSync(reportPath)),checkpoint=JSON.parse(readFileSync(checkpointPath));
const hash=b=>createHash('sha256').update(b).digest('hex');
assert.equal(hash(readFileSync(build.archive)),build.archive_sha256);
const db=new DatabaseSync(build.archive,{readOnly:true});
const decode=b=>new VectorTile(new PbfReader(gunzipSync(b)));
const totals={},named={};let count=0;
for(const row of db.prepare('SELECT tile_data FROM tiles WHERE zoom_level=14').iterate()){
 const tile=decode(row.tile_data);count++;
 for(const [key,layer] of Object.entries(tile.layers)){
  totals[key]=(totals[key]??0)+layer.length;
  for(let i=0;i<layer.length;i++){
   const f=layer.feature(i);assert.ok(f.loadGeometry().every(p=>p.length>0));
   if(f.properties.name||f.properties.name_en)named[key]=(named[key]??0)+1;
  }
 }
}
assert.equal(count,build.tiles_by_zoom['14']);
const addressChecks=[];
if(addressPath){
 const source=JSON.parse(readFileSync(addressPath));
 assert.equal(source.status,'passed');
 for(const [kind,p] of Object.entries(source.checkpoints)){
  const z=14,x=Math.floor((p.lon+180)/360*2**z),y=Math.floor((1-Math.asinh(Math.tan(p.lat*Math.PI/180))/Math.PI)/2*2**z);
  const row=db.prepare('SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?').get(z,x,2**z-1-y);
  assert.ok(row,'address checkpoint tile exists');const tile=decode(row.tile_data);
  const layer=tile.layers[kind==='address_point'?'addresses':'buildings'];
  assert.ok(layer,'address checkpoint layer exists');
  const matches=[];
  for(let i=0;i<layer.length;i++){const f=layer.feature(i);if(f.properties.name===p.name)matches.push(f);}
  assert.ok(matches.length>0,p.name+' independently named feature exists');
  for(const f of matches){
   const actual=Object.fromEntries(Object.entries(f.properties).filter(([k])=>k.startsWith('addr:')));
   assert.deepEqual(actual,p.address,p.name+' exact own address fields; no invented values');
  }
  addressChecks.push({kind,name:p.name,z,x,y,matched_features:matches.length,field_count:Object.keys(p.address).length,source_sha256:source.source_sha256,checkpoint_sha256:hash(readFileSync(addressPath)),tile_sha256:hash(row.tile_data)});
 }
}
const points=[
 {name:'Whitefield',lon:77.7497448,lat:12.9696365},
 {name:'Electronic City',lon:77.6686835,lat:12.8436448},
 {name:'Kengeri',lon:77.4842926,lat:12.9229728},
 {name:'Yelahanka',lon:77.5963454,lat:13.1006982},
 checkpoint,
];
const samples=points.map(p=>{
 const z=14,x=Math.floor((p.lon+180)/360*2**z),y=Math.floor((1-Math.asinh(Math.tan(p.lat*Math.PI/180))/Math.PI)/2*2**z);
 const row=db.prepare('SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?').get(z,x,2**z-1-y);
 assert.ok(row,p.name+' tile exists');const tile=decode(row.tile_data);
 assert.ok(tile.layers.buildings?.length>0,p.name+' buildings');
 assert.ok(tile.layers.roads?.length>0,p.name+' roads');
 const names=[];for(let i=0;i<tile.layers.buildings.length;i++){
  const f=tile.layers.buildings.feature(i);if(f.properties.name||f.properties.name_en)names.push(f.properties.name_en??f.properties.name);
 }
 if(p.name===checkpoint.name)assert.ok(names.includes(checkpoint.name),'Independent retained-source building name');
 return {...p,z,x,y,sha256:hash(row.tile_data),buildings:tile.layers.buildings.length,roads:tile.layers.roads.length,named_buildings:names.length,building_name_samples:names.slice(0,8)};
});
db.close();
writeFileSync(output,JSON.stringify({status:'passed',archive_sha256:build.archive_sha256,decoder:'@mapbox/vector-tile@3.0.0 / pbf@5.1.2',maxzoom_tiles_decoded:count,feature_occurrences:totals,named_feature_occurrences:named,address_checks:addressChecks,samples,scope:'Decoded tile occurrences include tile-edge duplication; not unique feature counts or municipal completeness.'},null,2)+'\n',{flag:'wx'});
console.log(JSON.stringify({status:'passed',maxzoom_tiles_decoded:count,feature_occurrences:totals,named_feature_occurrences:named}));
