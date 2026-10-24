import {test} from 'node:test';
import assert from 'node:assert/strict';
import {borderLength,checkCode,checkGeometry,checkPage,validPIN,bounds} from '../../apps/web/src/map/postal.ts';
const release={release_id:'00000000-0000-4000-8000-000000000701',boundary_release_id:'00000000-0000-4000-8000-000000000701',country_iso:'IN',sources:[]};
const target={country_iso:'IN',postal_code:'123456',release,offices:[],state:'AVAILABLE',geometry_available:true,dataset_complete:true};
const feature=(code='234567')=>({type:'Feature',id:'IN:'+code,properties:{postal_code:code,country_iso:'IN',boundary_release_id:release.boundary_release_id,relation:'EDGE_NEIGHBOUR',shared_border_m:.0001},geometry:{type:'Polygon',coordinates:[[[0,0],[1,0],[1,1],[0,0]]]}});
const page=()=>({type:'FeatureCollection',target,state:'COMPLETE',complete:true,adjacency_release_id:release.release_id,algorithm_version:'test',total_count:1,returned_count:1,next_cursor:null,features:[feature()]});
test('postal identity keeps six ASCII digits, country and boundary release',()=>{
 assert.equal(validPIN('012345'),true);for(const code of ['１２３４５６','12345a','12345',' 123456'])assert.equal(validPIN(code),false);
 assert.equal(checkCode(target,'123456'),target);for(const change of [{country_iso:'US'},{postal_code:'234567'},{state:'COMPLETE_EMPTY'},{release:{...release,release_id:'bad'}}])assert.throws(()=>checkCode({...target,...change},'123456'));
 const f=feature();assert.equal(checkGeometry(f,'234567',release.boundary_release_id),f);assert.deepEqual(bounds([f]),[[0,0],[1,1]]);
 for(const change of [{id:'IN:123456'},{properties:{...f.properties,boundary_release_id:'wrong'}},{geometry:{type:'Point',coordinates:[1,2]}},{geometry:{type:'Polygon',coordinates:[[[181,0]]]}}])assert.throws(()=>checkGeometry({...f,...change},'234567',release.boundary_release_id));
});
test('invalid page identities, counts, classifications, lengths and changed graph reject',()=>{
 assert.equal(checkPage(page(),target).returned_count,1);
 for(const change of [{complete:false},{total_count:129},{returned_count:0},{total_count:0},{target:{...target,release:{...release,boundary_release_id:'00000000-0000-4000-8000-000000000799'}}},{next_cursor:'',features:[]},{features:[feature(),feature()],returned_count:2,total_count:2}])assert.throws(()=>checkPage({...page(),...change},target));
 for(const [relation,length] of [['POINT_CONTACT',1],['EDGE_NEIGHBOUR',0],['EDGE_NEIGHBOUR',-1],['NEARBY',1],['EDGE_NEIGHBOUR',NaN]]){const p=page();p.features[0].properties.relation=relation;p.features[0].properties.shared_border_m=length;assert.throws(()=>checkPage(p,target));}
 assert.throws(()=>checkPage({...page(),algorithm_version:'changed'},target,page()));
 assert.equal(borderLength(.0001),'<0.01 m');assert.equal(borderLength(1.234),'1.23 m');assert.equal(borderLength(0),'0.00 m');
});
