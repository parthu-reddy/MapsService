import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {borderLength,checkCode,checkGeometry,checkPage,checkPostalPoint,postalRequest,validPIN,bounds}=await import('../../apps/web/src/map/postal.ts');
const release={release_id:'00000000-0000-4000-8000-000000000701',boundary_release_id:'00000000-0000-4000-8000-000000000701',country_iso:'IN',sources:[]};
const target={country_iso:'IN',postal_code:'123456',release,offices:[],state:'AVAILABLE',geometry_available:true,dataset_complete:true};
const feature=(code='234567')=>({type:'Feature',id:'IN:'+code,properties:{postal_code:code,country_iso:'IN',boundary_release_id:release.boundary_release_id,relation:'EDGE_NEIGHBOUR',shared_border_m:.0001},geometry:{type:'Polygon',coordinates:[[[0,0],[1,0],[1,1],[0,0]]]}});
const page=()=>({type:'FeatureCollection',target,state:'COMPLETE',complete:true,adjacency_release_id:release.release_id,algorithm_version:'test',total_count:1,returned_count:1,next_cursor:null,features:[feature()]});
test('postal identity keeps six ASCII digits, country and boundary release',()=>{
 assert.equal(validPIN('012345'),true);for(const code of ['１２３４５６','12345a','12345',' 123456'])assert.equal(validPIN(code),false);
 assert.equal(checkCode(target,'123456'),target);
 const geomUnavail={...target,state:'GEOMETRY_UNAVAILABLE',geometry_available:false};assert.equal(checkCode(geomUnavail,'123456').geometry_available,false);assert.equal(checkCode(geomUnavail,'123456').state,'GEOMETRY_UNAVAILABLE');
 const dataIncomp={...target,state:'INCOMPLETE_DATASET',dataset_complete:false};assert.equal(checkCode(dataIncomp,'123456').dataset_complete,false);assert.equal(checkCode(dataIncomp,'123456').state,'INCOMPLETE_DATASET');
 for(const change of [{country_iso:'US'},{postal_code:'234567'},{state:'COMPLETE_EMPTY'},{release:{...release,release_id:'bad'}},{release:{...release,country_iso:'US'}},{release:{...release,sources:null}},{offices:null},{geometry_available:'true'},{dataset_complete:'false'}])assert.throws(()=>checkCode({...target,...change},'123456'));
 const f=feature();assert.equal(checkGeometry(f,'234567',release.boundary_release_id),f);assert.deepEqual(bounds([f]),[[0,0],[1,1]]);
 const endpointF={...f,geometry:{type:'Polygon',coordinates:[[[-180,-90],[180,-90],[180,90],[-180,90],[-180,-90]]]}};assert.equal(checkGeometry(endpointF,'234567',release.boundary_release_id),endpointF);
 const multiF={type:'Feature',id:'IN:234567',properties:{postal_code:'234567',country_iso:'IN',boundary_release_id:release.boundary_release_id,relation:'EDGE_NEIGHBOUR',shared_border_m:.0001},geometry:{type:'MultiPolygon',coordinates:[[[[0,0],[10,0],[10,10],[0,10],[0,0]],[[2,2],[8,2],[8,8],[2,8],[2,2]]],[[[20,20],[30,20],[30,30],[20,30],[20,20]]]]}};assert.equal(checkGeometry(multiF,'234567',release.boundary_release_id),multiF);assert.deepEqual(bounds([multiF]),[[0,0],[30,30]]);
 for(const change of [{id:'IN:123456'},{properties:{...f.properties,boundary_release_id:'wrong'}},{geometry:{type:'Point',coordinates:[1,2]}},{geometry:{type:'Polygon',coordinates:[[[181,0]]]}},{geometry:{type:'Polygon',coordinates:[[[0,0,0],[1,0,0],[1,1,0],[0,0,0]]]}},{geometry:{type:'Polygon',coordinates:[[[NaN,0],[1,0],[1,1],[NaN,0]]]}},{geometry:{type:'Polygon',coordinates:[[[0,Infinity],[1,0],[1,1],[0,Infinity]]]}},{geometry:{type:'Polygon',coordinates:[[[0,91],[1,0],[1,1],[0,91]]]}}])assert.throws(()=>checkGeometry({...f,...change},'234567',release.boundary_release_id));
 const ring20k=Array.from({length:19999},(_,i)=>[Math.cos(2*Math.PI*i/19999)*.01,Math.sin(2*Math.PI*i/19999)*.01]);ring20k.push(ring20k[0]);assert.equal(ring20k.length,20000);assert.equal(checkGeometry({...f,geometry:{type:'Polygon',coordinates:[ring20k]}},'234567',release.boundary_release_id).type,'Feature');
 const ring20001=Array.from({length:20000},(_,i)=>[Math.cos(2*Math.PI*i/20000)*.01,Math.sin(2*Math.PI*i/20000)*.01]);ring20001.push(ring20001[0]);assert.equal(ring20001.length,20001);assert.throws(()=>checkGeometry({...f,geometry:{type:'Polygon',coordinates:[ring20001]}},'234567',release.boundary_release_id),/display budget/);
});
test('invalid page identities, counts, classifications, lengths and changed graph reject',()=>{
 assert.equal(checkPage(page(),target).returned_count,1);
 const emptyP={...page(),state:'COMPLETE_EMPTY',total_count:0,returned_count:0,features:[]};assert.equal(checkPage(emptyP,target).state,'COMPLETE_EMPTY');assert.equal(checkPage(emptyP,target).total_count,0);
 const pointP=page();pointP.features[0].properties.relation='POINT_CONTACT';pointP.features[0].properties.shared_border_m=0;assert.equal(checkPage(pointP,target).features[0].properties.shared_border_m,0);assert.equal(checkPage(pointP,target).features[0].properties.relation,'POINT_CONTACT');
 const feats16=Array.from({length:16},(_,i)=>feature(String(300000+i))),p16={...page(),total_count:16,returned_count:16,features:feats16};assert.equal(checkPage(p16,target).returned_count,16);
 const feats17=Array.from({length:17},(_,i)=>feature(String(300000+i)));assert.throws(()=>checkPage({...page(),total_count:17,returned_count:17,features:feats17},target));
 const p128={...page(),total_count:128,returned_count:1,next_cursor:'cursor-128'};assert.equal(checkPage(p128,target).total_count,128);assert.throws(()=>checkPage({...p128,total_count:129},target));
 const cur1024='c'.repeat(1024),cur1025='c'.repeat(1025),pCur={...page(),total_count:2,returned_count:1,next_cursor:cur1024};assert.equal(checkPage(pCur,target).next_cursor,cur1024);assert.throws(()=>checkPage({...pCur,next_cursor:cur1025},target));
 for(const change of [{complete:false},{returned_count:0},{total_count:0},{target:{...target,release:{...release,boundary_release_id:'00000000-0000-4000-8000-000000000799'}}},{next_cursor:'',features:[]},{features:[feature(),feature()],returned_count:2,total_count:2},{features:[feature('123456')]}])assert.throws(()=>checkPage({...page(),...change},target));assert.throws(()=>checkPage({...page(),features:[{...feature('123456'),id:'IN:12345a',properties:{...feature('123456').properties,postal_code:'12345a'}}]},target));
 for(const [relation,length] of [['POINT_CONTACT',1],['EDGE_NEIGHBOUR',0],['EDGE_NEIGHBOUR',-1],['NEARBY',1],['EDGE_NEIGHBOUR',NaN]]){const p=page();p.features[0].properties.relation=relation;p.features[0].properties.shared_border_m=length;assert.throws(()=>checkPage(p,target));}
 assert.throws(()=>checkPage({...page(),algorithm_version:'changed'},target,page()));
 const priorP={...page(),total_count:3,returned_count:1,next_cursor:'next-2'},page2={...page(),total_count:3,returned_count:1,next_cursor:'next-3',features:[feature('234568')]};
 assert.equal(checkPage(page2,target).returned_count,1);assert.equal(checkPage(page2,target,priorP).returned_count,1);
 assert.throws(()=>checkPage({...page2,adjacency_release_id:'00000000-0000-4000-8000-000000000799'},target,priorP));
 assert.throws(()=>checkPage({...page2,total_count:4},target,priorP));
 assert.equal(borderLength(.0001),'<0.01 m');assert.equal(borderLength(1.234),'1.23 m');assert.equal(borderLength(0),'0.00 m');
});

test('postal point candidates preserve exact coverage, ambiguity and distinct PINs',()=>{
 const a={country_iso:'IN',postal_code:'012345',on_boundary:true},b={...a,postal_code:'234567'};
 const both={release,state:'AMBIGUOUS_MATCH',supported_coverage:true,dataset_complete:true,ambiguous:true,matches:[a,b]};
 assert.equal(checkPostalPoint(both),both);
 const single={...both,state:'MATCH',ambiguous:false,matches:[a]};
 assert.equal(checkPostalPoint(single),single);
 assert.equal(checkPostalPoint({...both,state:'INCOMPLETE_DATASET',dataset_complete:false}).matches.length,2);
 assert.equal(checkPostalPoint({...single,state:'COMPLETE_EMPTY',matches:[]}).matches.length,0);
 assert.equal(checkPostalPoint({...single,state:'OUT_OF_COVERAGE',matches:[],dataset_complete:false,supported_coverage:false}).matches.length,0);
 for(const invalid of [
  {...both,matches:[a,a]},{...both,ambiguous:false},{...both,state:'MATCH'},
  {...both,supported_coverage:false},{...both,dataset_complete:false},
  {...both,release:{...release,boundary_release_id:'wrong'}},
  {...single,matches:[{...a,country_iso:'US'}]},{...single,matches:[{...a,on_boundary:'true'}]},
  {...both,matches:Array.from({length:129},(_,i)=>({...a,postal_code:String(i).padStart(6,'0')}))}
 ])assert.throws(()=>checkPostalPoint(invalid),/postal point result/);
});
test('a failed PIN request never tells a visitor an internal code',async()=>{
 const {COPY}=await import('../../apps/web/src/shell/copy.ts'),{ReleaseError}=await import('../../apps/web/src/map/release.ts');
 const ask=(answer,signal=new AbortController().signal)=>postalRequest('123456',new URLSearchParams(),signal,{fetch:async()=>answer()});
 for(const [code,said] of [['RELEASE_UNAVAILABLE',COPY.postal.temporarily],['RELEASE_CAPABILITY_UNAVAILABLE',COPY.postal.temporarily],['RELEASE_RELOAD_REQUIRED',COPY.postal.released],['RELEASE_CONTEXT_MISMATCH',COPY.postal.released]])
  await assert.rejects(ask(()=>{throw new ReleaseError(code);}),{message:said});
 await assert.rejects(ask(()=>new Response('<html>')),{message:COPY.postal.temporarily});
 await assert.rejects(ask(()=>Response.json({error:{code:'UNKNOWN_POSTAL_CODE'}},{status:404})),{message:COPY.postal.unknown});
 const stopped=new AbortController();stopped.abort();await assert.rejects(ask(()=>{throw new DOMException('Request cancelled','AbortError');},stopped.signal),{name:'AbortError'});
});
