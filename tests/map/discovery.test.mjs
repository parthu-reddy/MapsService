import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s==='./model'&&c.parentURL?.endsWith('/discovery.ts')?'./model.ts':s,c);}});
const {checkSearchPage,coordinateEndpoint,featureEndpoint,sameFeature,searchText}=await import('../../apps/web/src/map/discovery.ts');
const release={release_id:'00000000-0000-4000-8000-000000001101',index_release:'sha256:'+'a'.repeat(64),source_id:'owned',source_sha256:'b'.repeat(64),prepared_sha256:'c'.repeat(64),coverage_release_id:'00000000-0000-4000-8000-000000001101',source_effective_at:null,production_admitted:false};
const feature={id:'osm:node:9007199254740993',osm_type:'node',osm_id:'9007199254740993',name:'<img onerror=alert(1)>',label:{text:'Second place',language:'en',basis:'source_name'},category:null,address:{street:'Literal text'},geometry:{type:'Point',coordinates:[77.602,12.97]},geometry_status:'available',supported_coverage:true};
const page=()=>({release:structuredClone(release),features:[structuredClone(feature)],next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}});
test('chosen source identity and exact point survive without deriving polygon centroids',()=>{
 const p=checkSearchPage(page());assert.deepEqual(featureEndpoint(p.features[0],p.release).point,[77.602,12.97]);assert.equal(featureEndpoint(feature,release).id,'osm:node:9007199254740993');assert.equal(featureEndpoint({...feature,geometry:{type:'Polygon',coordinates:[]}},release),null);
 const other=structuredClone(feature);other.geometry.coordinates[0]=77.603;assert.equal(sameFeature(feature,other),false);assert.equal(sameFeature(feature,structuredClone(feature)),true);
});
test('response validation rejects source skew duplicates malformed geometry and invented certainty',()=>{
 for(const mutate of [p=>p.release.index_release='x',p=>p.release.production_admitted=true,p=>p.release.source_sha256='x',p=>p.interpretation.address_verified=true,p=>p.interpretation.ambiguity='resolved',p=>p.features.push(p.features[0]),p=>p.features[0].osm_id='12',p=>p.features[0].geometry.coordinates=[NaN,12],p=>p.features[0].geometry.coordinates=[[77,12]],p=>p.features[0].supported_coverage=false,p=>p.features[0].geometry=null,p=>p.features[0].label=null,p=>p.features[0].address=null,p=>p.features=Array(51).fill(feature)]){const p=page();mutate(p);assert.throws(()=>checkSearchPage(p),/inconsistent/);}
 assert.throws(()=>checkSearchPage(page(),{...release,index_release:'sha256:'+'d'.repeat(64)}),/changed/);
});
test('query budget is UTF-8 bytes and inert strings stay data',()=>{
 assert.equal(searchText('é'.repeat(64)).length,64);assert.throws(()=>searchText('é'.repeat(65)));assert.throws(()=>searchText(''));assert.throws(()=>searchText('a\n'));assert.equal(searchText('<script>literal</script>'),'<script>literal</script>');
});
test('coordinate dispatch binds the exact explicit query and postal coverage identity',()=>{
 const v={kind:'coordinate',location:{lon:77.6,lat:12.98},postal:{matches:[],supported_coverage:true,release:{country_iso:'IN',release_id:release.release_id,coverage_release_id:release.coverage_release_id}}};
 assert.deepEqual(coordinateEndpoint('latlon:12.98,77.6',v).point,[77.6,12.98]);assert.match(coordinateEndpoint('lonlat:77.6,12.98',v).release,/coverage/);
 assert.throws(()=>coordinateEndpoint('lonlat:77.61,12.98',v));assert.throws(()=>coordinateEndpoint('place:example',v));assert.throws(()=>coordinateEndpoint('lonlat:77.6,12.98',{...v,postal:{...v.postal,supported_coverage:false}}));
});
