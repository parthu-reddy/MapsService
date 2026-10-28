import {test} from 'node:test';
import assert from 'node:assert/strict';
import {overlayTile,privateAreas} from '../../apps/web/src/map/private-areas.ts';
const id='11111111-1111-4111-8111-111111111111';
const collection=()=>({type:'FeatureCollection',features:[{type:'Feature',id,properties:{id,revision:1,document_sha256:'a'.repeat(64),name:'Owned area'},geometry:{type:'Polygon',coordinates:[[[77,12],[78,12],[78,13],[77,12]]]}}]});
test('private display collections bind unique resource revisions and bounded geometry',()=>{
 assert.deepEqual(privateAreas(collection()),collection());for(const mutate of [v=>v.features.push(v.features[0]),v=>v.features[0].properties.revision=0,v=>v.features[0].properties.role='publisher',v=>v.features[0].id='../other',v=>v.features[0].geometry.coordinates[0][0]=[999,12],v=>v.features[0].geometry.coordinates[0].pop()]){const v=collection();mutate(v);assert.throws(()=>privateAreas(v));}
});
test('viewport tile selection covers the whole view and fences invalid/world-wrap input',()=>{assert.equal(overlayTile(-180,-85,180,85,18),'0/0/0');assert.equal(overlayTile(170,-1,190,1,18),'0/0/0');assert.match(overlayTile(77.59,12.97,77.61,12.99,14),/^\d+\/\d+\/\d+$/);assert.throws(()=>overlayTile(NaN,12,78,13,14));});

test('overlay vertex and feature caps accept the boundary and refuse the next value',()=>{
 const ring=count=>{const points=Array.from({length:count-1},(_,i)=>{const a=i/(count-1)*Math.PI*2;return [77.6+0.0001*Math.cos(a),12.98+0.0001*Math.sin(a)];});return [...points,points[0]];};
 const v=collection();v.features[0].geometry.coordinates=[ring(5000)];assert.equal(privateAreas(v).features.length,1);v.features[0].geometry.coordinates=[ring(5001)];assert.throws(()=>privateAreas(v));
 const many=collection();many.features=Array.from({length:49},(_,i)=>{const f=collection().features[0];f.id=f.properties.id=`11111111-1111-4111-8111-${String(i).padStart(12,'0')}`;return f;});assert.equal(privateAreas(many).features.length,49);const extra=collection().features[0];many.features.push(extra);assert.throws(()=>privateAreas(many));
});
