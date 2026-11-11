import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
// Model transport uses a fixed same-origin base in place of Vite's build-time env.
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/src/')&&s.startsWith('.')&&!s.endsWith('.ts')?s+'.ts':s,c);},load(url,c,next){const loaded=next(url,c);return url.endsWith('/map/saved-route.ts')?{...loaded,source:loaded.source.toString().replaceAll('import.meta.env.BASE_URL',"'/'")}:loaded;}});
const {parseView,viewLink,DEFAULT_VIEW,DEFAULT_FILTERS,VIEW_LINK_BYTES}=await import('../../apps/web/src/map/model.ts');
const {savedRoute,changeRouteArchive,createSavedRoute,renameSavedRoute,replaceSavedRoute,putPathNote,removePathNote,noteFields,scopeAnchors,mutateSavedRoute,SavedRouteFailure}=await import('../../apps/web/src/map/saved-route.ts');
const uuid='00000000-0000-4000-8000-000000000701',hash='a'.repeat(64);
test('bounded links preserve public references and release identity, excluding private data',()=>{
 const selection={pin:{code:'012345',release:uuid,corners:true},search:{id:'osm:node:9007199254740993',release:uuid,index:'sha256:'+hash},tile:{id:'osm:way:1',release:hash},private:'raw geometry and session token'};
 const link=viewLink('https://example.org/maps/?token=secret#private',DEFAULT_VIEW,DEFAULT_FILTERS,selection);
 assert(!link.includes('private'));assert(!link.includes('secret'));assert.deepEqual(parseView(new URL(link).search).selection,{pin:selection.pin,search:selection.search,tile:selection.tile});
 assert.equal(parseView('?pin=012345&postal_release='+uuid+'&corners=0').selection.pin.corners,undefined);
 assert.equal(parseView('?pin=012345&postal_release='+uuid+'&corners=1').selection.pin.corners,true);
 for(const query of ['?pin=012345','?postal_release='+uuid,'?tile=osm:way:1','?tile_release='+hash,
  '?feature=osm:node:1','?search_release='+uuid,'?index=sha256:'+hash,
  '?feature=osm:node:1&index=sha256:'+hash,'?search_release='+uuid+'&index=sha256:'+hash,
  '?pin=012345&postal_release='+uuid+'&corners=2','?corners=1',
  '?pin=１２３４５６&postal_release='+uuid,'?feature=osm:node:1&search_release='+uuid,'?tile=osm:way:1&tile_release='+hash+'&tile_release='+hash,'?style=https://hostile.example/style','?z=Infinity','?z=%zz','?name='+('a'.repeat(VIEW_LINK_BYTES))])assert.throws(()=>parseView(query),query.slice(0,80));
 for(const n of [VIEW_LINK_BYTES-1,VIEW_LINK_BYTES])assert.doesNotThrow(()=>parseView('?lon='+'0'.repeat(n-5)));assert.throws(()=>parseView('?lon='+'0'.repeat(VIEW_LINK_BYTES-4)));
 assert.throws(()=>viewLink('javascript:alert(1)',DEFAULT_VIEW,DEFAULT_FILTERS));assert.throws(()=>viewLink('https://user:pass@example.org/',DEFAULT_VIEW,DEFAULT_FILTERS));
 assert.doesNotThrow(()=>parseView('?lon=-180&lat=-85.051129&z=0&pitch=0&bearing=-180'));
 assert.doesNotThrow(()=>parseView('?lon=180&lat=85.051129&z=22&pitch=60&bearing=180'));
});
test('private saved path validates exact hash, identity, state and native direction before display',async()=>{
 const rows=JSON.parse(await readFile(new URL('../fixtures/savedroutes/native-directions.json',import.meta.url)));const r=rows[0],direction=r.body.routes[0];
 const path={schema_version:1,selection:{set_id:r.body.id,selected_alternative:0,coverage_snapshot:r.body.coverage_snapshot,coverage_source_release_id:r.body.coverage_source_release_id,profile_gate:r.body.profile_gate},options:{profile:r.request.profile},direction};
 const raw=JSON.stringify(path),value={id:uuid,revision:2,name:'Private path',state:'active',path_revision:1,annotations:[],path_json:raw,path_sha256:createHash('sha256').update(raw).digest('hex')};
 const set={...r.body,save_selection:'a'.repeat(64)};const command=createSavedRoute(set,0,'Exact choice');assert.deepEqual(JSON.parse(command.body),{name:'Exact choice',selection:{token:'a'.repeat(64),set_id:r.body.id,direction_id:direction.id,selected_alternative:0,computed_at_utc:direction.computed_at_utc}});assert(!command.body.includes('coordinates'));assert.match(command.key,/^[a-f0-9-]{36}$/);assert.throws(()=>createSavedRoute(set,3,'Invalid alternative'));assert.throws(()=>createSavedRoute({...set,save_selection:'forged'},0,'Invalid token'));assert.throws(()=>createSavedRoute(set,0,' '));assert.equal(renameSavedRoute(value,'Name only').etag,`"saved-route:${uuid}:2"`);
 for(const state of ['active','archived']){const operation=changeRouteArchive({...value,state});assert.equal(operation.path,'/'+uuid+'/'+(state==='active'?'archive':'restore'));assert.equal(operation.etag,`"saved-route:${uuid}:2"`);assert.equal(operation.body,'{}');assert.match(operation.key,/^[a-f0-9-]{36}$/);}
 const replacement=replaceSavedRoute(value,set,0);assert.equal(replacement.path,'/'+uuid+'/path');assert.equal(replacement.etag,`"saved-route:${uuid}:2"`);assert(!replacement.body.includes('coordinates'));assert.equal(JSON.parse(replacement.body).selection.computed_at_utc,direction.computed_at_utc);
 const attrs='{"note":"<script>inert</script>","exact":0.12345678901234567890123456789,"empty":"","none":null,"flag":false}';
 const put=putPathNote({...value,direction},'',{kind:'point',start:{leg:0,segment:0,fraction_ppm:500000}},attrs),body=JSON.parse(put.body);assert(body.record_json.includes('0.12345678901234567890123456789'));assert.equal(body.path_revision,1);assert.equal(body.scope.kind,'point');
 const note={id:uuid,revision:1,path_revision:1,record_json:body.record_json,scope:body.scope,anchors:scopeAnchors(direction,body.scope)};assert.equal(noteFields(note),attrs);
 const annotated={...value,annotations:[note]};assert.equal((await savedRoute(annotated,uuid)).annotations.length,1);assert.equal(removePathNote(annotated,uuid).body,'{}');assert.throws(()=>removePathNote(value,uuid));
 for(const scope of [{kind:'point',start:{leg:0,segment:0,fraction_ppm:1000001}},{kind:'segment',start:{leg:0,segment:0,fraction_ppm:4},end:{leg:0,segment:0,fraction_ppm:4}},{kind:'whole_route',start:{leg:0,segment:0,fraction_ppm:0}}])assert.throws(()=>putPathNote({...value,direction},'',scope,attrs));
 for(const change of [{path_revision:2},{record_json:body.record_json.replace('"subject_revision":"1"','"subject_revision":"2"')},{anchors:[[0,0]]}])await assert.rejects(savedRoute({...value,annotations:[{...note,...change}]},uuid));
 assert.throws(()=>putPathNote({...value,direction},'',{kind:'whole_route'},'{"x":1,"x":2}'));
 await assert.rejects(savedRoute(value,uuid,1));
 const out=await savedRoute(value,uuid,2);assert.equal(out.direction.id,direction.id);assert.equal(out.path_json,raw);
 for(const change of [{id:'../outside'},{revision:1.5},{path_revision:3},{path_sha256:'b'.repeat(64)},{state:'published'},{path_json:raw.replace('drive','walk')}])await assert.rejects(savedRoute({...value,...change},uuid));
});

test('saved route transport preserves numeric denial without exposing server text and binds mutation receipts',async()=>{
 const original=globalThis.fetch,op={path:'/'+uuid+'/name',key:'original-key',etag:'"saved-route:'+uuid+':1"',body:'{"name":"private"}'};
 try{
  for(const status of [401,403,404])for(const body of ['PRIVATE_SERVER_CANARY','PRIVATE_SERVER_CANARY'.repeat(2048)]){globalThis.fetch=async()=>new Response(body,{status});await assert.rejects(mutateSavedRoute(op,new AbortController().signal,'a'.repeat(43)),e=>e instanceof SavedRouteFailure&&e.status===status&&!e.message.includes('PRIVATE_SERVER_CANARY'));}
  globalThis.fetch=async()=>new Response(JSON.stringify({resource_id:'00000000-0000-4000-8000-000000000702',event_id:uuid,revision:2}));await assert.rejects(mutateSavedRoute(op,new AbortController().signal,'a'.repeat(43)),/Invalid save reply/);
  globalThis.fetch=async()=>new Response(JSON.stringify({resource_id:uuid,event_id:uuid,revision:2}));assert.equal(await mutateSavedRoute(op,new AbortController().signal,'a'.repeat(43)),uuid);
 }finally{globalThis.fetch=original;}
});
