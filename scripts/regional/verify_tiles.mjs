// Independent complete tile decoding and original source ID/canary checks.
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {gunzipSync} from 'node:zlib';
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../../experiments/P02/package.json',import.meta.url));
const {VectorTile}=require('@mapbox/vector-tile'),{PbfReader}=require('pbf');
const [bundle,output]=process.argv.slice(2),manifest=JSON.parse(readFileSync(bundle+'/manifest.json'));
const oracle=JSON.parse(readFileSync('evidence/P04/actual-region-runs/20261025T184845.955377Z/oracle.json'));
const index=JSON.parse(readFileSync(bundle+'/source/feature-index.json'));
let tiles=0,features=0;const layers={},canaries=new Set();
for(const [name,want] of Object.entries(manifest.files_sha256)){
 if(!name.startsWith('tiles/'))continue;const raw=readFileSync(bundle+'/'+name);assert.equal(createHash('sha256').update(raw).digest('hex'),want);const tile=new VectorTile(new PbfReader(gunzipSync(raw))),[z,x,y]=name.slice(6,-4).split('/').map(Number);tiles++;
 for(const [layerName,layer] of Object.entries(tile.layers)){
  layers[layerName]=(layers[layerName]??0)+layer.length;
  for(let i=0;i<layer.length;i++){
   const f=layer.feature(i),p=f.properties;features++;
   assert.match(p.feature_ref,/^osm:(node|way|relation):[1-9][0-9]{0,18}$/);assert.equal(p.feature_ref,`osm:${p.osm_type}:${p.osm_id}`);assert.ok(index[p.feature_ref],'Every displayed original source identity has a canonical record');
   assert.ok(f.loadGeometry().every(part=>part.length&&part.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.y))));
   for(const c of oracle.canaries){if(p.feature_ref!==`osm:${c.osm_type}:${c.osm_id}`)continue;const g=f.toGeoJSON(x,y,z).geometry;if(g.type==='Point'&&Math.abs(g.coordinates[0]-c.lon)<.0002&&Math.abs(g.coordinates[1]-c.lat)<.0002&&(p.name_en??p.name)===c.name)canaries.add(c.osm_id);}
  }
 }
}
assert.equal(tiles,60);assert.equal(canaries.size,3);for(const l of ['roads','buildings','pois','water'])assert.ok(layers[l]>0);
writeFileSync(output,JSON.stringify({status:'passed',tiles,features,layers,source_canaries:[...canaries],manifest_sha256:createHash('sha256').update(readFileSync(bundle+'/manifest.json')).digest('hex'),scope:'All regional tiles decode with exact original OSM identities and independent source checkpoints; no national/source admission acceptance.'},null,2)+'\n',{flag:'wx'});
