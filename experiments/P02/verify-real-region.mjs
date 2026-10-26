// Reuse the locked independent decoder for every actual-region tile.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,writeFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
const [reportPath,oraclePath,output]=process.argv.slice(2),report=JSON.parse(readFileSync(reportPath)),oracle=JSON.parse(readFileSync(oraclePath));
assert.equal(report.status,'passed');
assert.equal(createHash('sha256').update(readFileSync(report.tiles.archive)).digest('hex'),report.tiles.sha256);
const db=new DatabaseSync(report.tiles.archive,{readOnly:true});let tiles=0,features=0;const layers={},checks=[];
for(const row of db.prepare('SELECT tile_data FROM tiles').iterate()){
 const tile=new VectorTile(new PbfReader(gunzipSync(row.tile_data)));tiles++;
 for(const [name,layer] of Object.entries(tile.layers)){
  layers[name]=(layers[name]??0)+layer.length;
  for(let i=0;i<layer.length;i++){const geometry=layer.feature(i).loadGeometry();assert.ok(geometry.length>0);assert.ok(geometry.every(part=>part.length>0&&part.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y))));features++;}
 }
}
assert.equal(tiles,Object.values(report.tiles.tiles_by_zoom).reduce((a,b)=>a+b,0));
assert.ok(layers.roads>0&&layers.buildings>0&&layers.pois>0&&layers.water>0);
for(const c of oracle.canaries){
 const z=14,x=Math.floor((c.lon+180)/360*2**z),y=Math.floor((1-Math.asinh(Math.tan(c.lat*Math.PI/180))/Math.PI)/2*2**z);
 const row=db.prepare('SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?').get(z,x,2**z-1-y);
 assert.ok(row);const tile=new VectorTile(new PbfReader(gunzipSync(row.tile_data))),layer=tile.layers.pois;assert.ok(layer);
 let match=false;
 for(let i=0;i<layer.length;i++){
  const f=layer.feature(i),name=f.properties.name_en??f.properties.name;
  if(name!==c.name)continue;
  const g=f.toGeoJSON(x,y,z).geometry;
  if(g.type==='Point'&&Math.abs(g.coordinates[0]-c.lon)<.0002&&Math.abs(g.coordinates[1]-c.lat)<.0002)match=true;
 }
 assert.ok(match,'Independent source name and quantized location: '+c.name);checks.push({osm_id:c.osm_id,name:c.name,z,x,y});
}
db.close();writeFileSync(output,JSON.stringify({status:'passed',tiles,features,layers,source_canaries:checks,archive_sha256:report.tiles.sha256,scope:'Decoded actual pilot and source checkpoints; no complete cartographic, coastline or national acceptance.'},null,2)+'\n',{flag:'wx'});
