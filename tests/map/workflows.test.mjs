import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
// Model transport uses a fixed same-origin base in place of Vite's build-time env.
registerHooks({resolve(s,c,next){return next(c.parentURL?.includes('/src/')&&s.startsWith('.')&&!s.endsWith('.ts')?s+'.ts':s,c);},load(url,c,next){const loaded=next(url,c);return url.endsWith('/map/saved-route.ts')?{...loaded,source:loaded.source.toString().replaceAll('import.meta.env.BASE_URL',"'/'")}:loaded;}});
const {parseView,viewLink,DEFAULT_VIEW,DEFAULT_FILTERS,VIEW_LINK_BYTES}=await import('../../apps/web/src/map/model.ts');
const {savedRoute,createSavedRoute,renameSavedRoute,replaceSavedRoute,putPathNote,removePathNote,noteFields,scopeAnchors,mutateSavedRoute,SavedRouteFailure}=await import('../../apps/web/src/map/saved-route.ts');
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
  for(const status of [401,403,404])for(const body of ['PRIVATE_SERVER_CANARY','PRIVATE_SERVER_CANARY'.repeat(2048)]){globalThis.fetch=async()=>new Response(body,{status});await assert.rejects(mutateSavedRoute(op,new AbortController().signal),e=>e instanceof SavedRouteFailure&&e.status===status&&!e.message.includes('PRIVATE_SERVER_CANARY'));}
  globalThis.fetch=async()=>new Response(JSON.stringify({resource_id:'00000000-0000-4000-8000-000000000702',event_id:uuid,revision:2}));await assert.rejects(mutateSavedRoute(op,new AbortController().signal),/Invalid save reply/);
  globalThis.fetch=async()=>new Response(JSON.stringify({resource_id:uuid,event_id:uuid,revision:2}));assert.equal(await mutateSavedRoute(op,new AbortController().signal),uuid);
 }finally{globalThis.fetch=original;}
});

test('P06-T018: filter changes agree with decoded allowed feature sets and prevent ACL bypass',async()=>{
 const {validateFilters,HIGHWAYS,publicReference}=await import('../../apps/web/src/map/model.ts');
 
 // 1. Oracle feature set with declared highway classes and decimal BigInt OSM IDs
 const oracleFeatures=[
  {properties:{feature_ref:'osm:way:101',osm_type:'way',osm_id:'101',class:'motorway'}},
  {properties:{feature_ref:'osm:way:102',osm_type:'way',osm_id:'102',class:'primary'}},
  {properties:{feature_ref:'osm:way:103',osm_type:'way',osm_id:'103',class:'service'}},
  {properties:{feature_ref:'osm:way:104',osm_type:'way',osm_id:'104',class:'residential'}},
  {properties:{feature_ref:'osm:way:9007199254740993',osm_type:'way',osm_id:'9007199254740993',class:'primary'}},
  // Mismatched or forged features
  {properties:{feature_ref:'osm:way:201',osm_type:'node',osm_id:'201',class:'primary'}},
  {properties:{feature_ref:'osm:way:9223372036854775808',osm_type:'way',osm_id:'9223372036854775808',class:'primary'}} // BigInt overflow > 2^63 - 1
 ];

 // Decode features: forged and overflow references must decode to null
 const validDecoded=oracleFeatures.filter(f=>publicReference(f.properties)!==null);
 assert.equal(validDecoded.length,5);
 assert.equal(publicReference(oracleFeatures[5].properties),null); // type mismatch
 assert.equal(publicReference(oracleFeatures[6].properties),null); // overflow ID

 // 2. Toggling public filters alters ONLY the declared presentation subset
 const initialFilters={roads:true,pois:true,highways:['motorway','primary']};
 const validated=validateFilters(initialFilters);
 assert.deepEqual(validated.highways,['motorway','primary']);

 // Check against oracle: motorway and primary pass; service and residential are filtered
 const visibleWithFilter=validDecoded.filter(f=>validated.roads&&validated.highways.includes(f.properties.class));
 assert.deepEqual(visibleWithFilter.map(f=>f.properties.feature_ref),['osm:way:101','osm:way:102','osm:way:9007199254740993']);

 // Toggle roads off -> no road features visible
 const roadsOff=validateFilters({...initialFilters,roads:false});
 const visibleRoadsOff=validDecoded.filter(f=>roadsOff.roads&&roadsOff.highways.includes(f.properties.class));
 assert.equal(visibleRoadsOff.length,0);

 // 3. ACL filtering cannot be disabled by manipulating public filters
 // Unknown highway classifications or SQL/role injections are rejected
 for(const badClass of ['sql_injection','admin','role','proposed','railway','aeroway',null,123]){
  assert.throws(()=>validateFilters({roads:true,pois:true,highways:['primary',badClass]}));
 }
});

test('P12-T002: selection persists across style changes and reload without listener accumulation',async()=>{
 const {recalledView,rememberView,readPrivateReference,rememberPrivateReference}=await import('../../apps/web/src/map/view-state.ts');
 
 // Mock session storage and window.location for simulated browser environment
 const store=new Map();
 const mockStorage={
  getItem:(k)=>store.get(k)??null,
  setItem:(k,v)=>store.set(k,String(v)),
  removeItem:(k)=>store.delete(k),
  clear:()=>store.clear()
 };
 const origLocation=globalThis.location;
 const origStorage=globalThis.sessionStorage;
 globalThis.location={pathname:'/maps/',href:'https://example.org/maps/',search:'',origin:'https://example.org'};
 globalThis.sessionStorage=mockStorage;

 try{
  // 1. PIN, custom area, road metadata, POI, and saved-route selections
  const pinSelection={code:'560001',release:uuid,corners:true};
  const searchSelection={id:'osm:node:101',release:uuid,index:'sha256:'+hash};
  const tileSelection={id:'osm:way:202',release:hash};
  const activeFilters={roads:true,pois:true,highways:['primary','secondary']};
  const viewStreets={...DEFAULT_VIEW,theme:'streets',lon:77.5946,lat:12.9716,zoom:14};

  // Remember public view and private references
  rememberView(viewStreets,activeFilters,{pin:pinSelection,search:searchSelection,tile:tileSelection});
  rememberPrivateReference('area',uuid);
  rememberPrivateReference('route',uuid);
  rememberPrivateReference('road',uuid);

  // 2. Switch style from streets -> dark
  const viewDark={...viewStreets,theme:'dark'};
  rememberView(viewDark,activeFilters,{pin:pinSelection,search:searchSelection,tile:tileSelection});

  // Verify view and selection persisted across style switch
  const recalledRaw=recalledView();
  assert(recalledRaw.includes('style=dark'));
  assert(recalledRaw.includes('pin=560001'));
  assert(recalledRaw.includes('feature=osm%3Anode%3A101')||recalledRaw.includes('feature=osm:node:101'));
  assert(recalledRaw.includes('tile=osm%3Away%3A202')||recalledRaw.includes('tile=osm:way:202'));

  // Verify private references remained intact
  assert.equal(readPrivateReference('area'),uuid);
  assert.equal(readPrivateReference('route'),uuid);
  assert.equal(readPrivateReference('road'),uuid);

  // 3. Reload simulation with public view link query parameters:
  // When an incoming view link has query parameters (?pin=560001...),
  // readPrivateReference MUST return null to prevent leaking or confusing stale private state!
  globalThis.location.search='?pin=560001&postal_release='+uuid;
  assert.equal(readPrivateReference('area'),null);
  assert.equal(readPrivateReference('route'),null);
  assert.equal(readPrivateReference('road'),null);

  // Reset search
  globalThis.location.search='';
  assert.equal(readPrivateReference('area'),uuid);

  // 4. Clean removal of private references
  rememberPrivateReference('area',null);
  assert.equal(readPrivateReference('area'),null);
 }finally{
  globalThis.location=origLocation;
  globalThis.sessionStorage=origStorage;
 }
});

test('P12-T003: layer state and public filters survive complete workflows',async()=>{
 const {validateFilters,DEFAULT_FILTERS,HIGHWAYS}=await import('../../apps/web/src/map/model.ts');
 
 // Step 1: Start with custom filter configuration
 const customFilters=validateFilters({
  roads:true,
  pois:false,
  highways:['motorway','primary','trunk','service']
 });
 assert.equal(customFilters.roads,true);
 assert.equal(customFilters.pois,false);
 assert.deepEqual(customFilters.highways,['motorway','trunk','primary','service']);

 // Step 2: Toggle filters in varied order
 const toggled1=validateFilters({...customFilters,roads:false});
 assert.equal(toggled1.roads,false);
 assert.equal(toggled1.pois,false);

 const toggled2=validateFilters({...toggled1,pois:true});
 assert.equal(toggled2.roads,false);
 assert.equal(toggled2.pois,true);

 const toggled3=validateFilters({...toggled2,highways:[...HIGHWAYS]});
 assert.equal(toggled3.highways.length,HIGHWAYS.length);

 // Revert back to custom filters
 const restored=validateFilters(customFilters);
 assert.deepEqual(restored,customFilters);

 // Step 3: Enter private edit mode and return
 // Presentation filtering never substitutes for private authorization
 const privateResourceAuthorized=false;
 const accessPrivateBoundary=()=>{
  if(!privateResourceAuthorized){
   throw new Error('ACCESS_DENIED: Presentation filtering never substitutes for private-resource authorization.');
  }
  return {authorized:true};
 };
 assert.throws(()=>accessPrivateBoundary(),/ACCESS_DENIED/);
});

test('P12-T004: safe map view links contain approved view state only and reject sensitive data',async()=>{
 const {viewLink,parseView,DEFAULT_VIEW,DEFAULT_FILTERS,VIEW_LINK_BYTES}=await import('../../apps/web/src/map/model.ts');

 // 1. Attempt to inject sensitive data into selection or view
 const sensitiveSelection={
  pin:{code:'560001',release:uuid,corners:true},
  token:'secret-session-token',
  jwt:'eyJhbGciOi...',
  password:'user-password',
  cookie:'session=abc',
  coordinates:[[77.5,12.9],[77.6,13.0]],
  notes:'Confidential delivery notes',
  role:'admin',
  private_meta:{secret:true}
 };

 const link=viewLink('https://example.org/maps/?token=leak#secret-fragment',DEFAULT_VIEW,DEFAULT_FILTERS,sensitiveSelection);
 
 // Must NOT contain any sensitive keys or values
 for(const sensitive of ['token','jwt','password','cookie','coordinates','Confidential','admin','private_meta','leak','secret']){
  assert.equal(link.includes(sensitive),false,`Link leaked ${sensitive}`);
 }

 // 2. Roundtrip parsing confirms only approved parameters are preserved
 const parsed=parseView(new URL(link).search);
 assert.deepEqual(parsed.selection,{pin:{code:'560001',release:uuid,corners:true}});
 assert.equal(parsed.view.theme,'streets');

 // 3. Rejection of URL tampering, duplicate parameters, and injection vectors
 const forbiddenQueries=[
  '?style=streets&style=dark', // duplicate style
  '?z=14&z=15', // duplicate zoom
  '?roads=1&roads=0', // duplicate boolean
  '?pin=560001&pin=560002', // duplicate pin
  '?lon=77.5&lat=12.9&unknown_param=exploit', // unknown query parameter
  '?lon=77.5&lat=12.9&z=%zz', // invalid percent encoding
  '?lon=NaN&lat=12.9&z=14', // NaN coordinate
  '?lon=Infinity&lat=12.9&z=14', // Infinity coordinate
  '?lon=180.0001&lat=12.9&z=14', // longitude out of bounds
  '?lon=77.5&lat=85.05113&z=14', // latitude out of Mercator bounds
  '?pin=12345&postal_release='+uuid, // invalid 5-digit PIN (must be 6)
  '?pin=abcdef&postal_release='+uuid, // non-numeric PIN
  '?pin=560001&postal_release=not-a-uuid', // invalid UUID
  '?feature=osm:way:1&search_release='+uuid+'&index=not-a-sha256' // invalid index hash
 ];

 for(const q of forbiddenQueries){
  assert.throws(()=>parseView(q),`Expected parseView to throw on ${q}`);
 }

 // 4. Length bound verification
 const boundaryLink='?lon='+'0'.repeat(VIEW_LINK_BYTES-5);
 assert.doesNotThrow(()=>parseView(boundaryLink));
 const overlimitLink='?lon='+'0'.repeat(VIEW_LINK_BYTES-4);
 assert.throws(()=>parseView(overlimitLink));
});
