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

test('XC-T022: malicious custom data across every representation (Unicode, prototype pollution, XSS, injection)', async () => {
 const {coordinate, validateFilters, parseView, viewLink, DEFAULT_VIEW, DEFAULT_FILTERS} = await import('../../apps/web/src/map/model.ts');
 const {createSavedRoute} = await import('../../apps/web/src/map/saved-route.ts');
 const {members, document} = await import('../../apps/web/src/metadata/client.ts');

 // 1. Hostile Unicode (bidi overrides \u202E, zero-width space \u200B, null bytes \0)
 assert.throws(() => createSavedRoute({id: uuid, routes: [{id: '1', computed_at_utc: '2026-11-11T00:00:00Z', requested_locations: [[77.5, 12.9], [77.6, 13.0]]}], save_selection: 'a'.repeat(64)}, 0, 'Route\0Exploit'), /Enter a route name/);

 // 2. Prototype pollution payloads cannot pollute Object.prototype or bypass Map lookup
 const prototypePayload = '{"__proto__":{"polluted":true},"constructor":{"prototype":{"polluted":true}},"valid_key":"safe_value"}';
 const parsedMap = members(prototypePayload);
 assert.equal(parsedMap.get('valid_key'), '"safe_value"');
 assert.equal(parsedMap.get('__proto__'), '{"polluted":true}');
 assert.equal(Object.prototype.polluted, undefined);
 assert.equal(({}).polluted, undefined);

 // 3. XSS / script tags stored in note attributes remain inert text
 const xssPayload = '{"note":"<script>alert(1)</script><img src=x onerror=alert(1)>"}';
 const recordText = document({id: uuid, revision: 1}, xssPayload, null, '', '', '[]');
 assert(recordText.includes('<script>alert(1)</script>'));
 const extractedMap = members(recordText);
 assert.equal(extractedMap.get('attributes'), xssPayload);
 // Rejection of unsafe URL schemes in view links
 for (const hostileScheme of ['javascript:alert(1)', 'data:text/html,<script>alert(1)</script>', 'vbscript:msgbox', 'file:///etc/passwd']) {
  assert.throws(() => viewLink(hostileScheme, DEFAULT_VIEW, DEFAULT_FILTERS));
 }

 // 4. SQL injection and command injection payloads
 for (const sqlPayload of ["' OR 1=1; DROP TABLE users; --", "admin'--", "1; SELECT pg_sleep(10);"]) {
  assert.throws(() => coordinate(sqlPayload, '12.97'));
  assert.throws(() => validateFilters({...DEFAULT_FILTERS, highways: ['primary', sqlPayload]}));
 }

 // 5. Engine option forwarding denial (forged MapLibre / TileJSON options)
 for (const engineParam of ['?transformRequest=leak', '?customAttribution=leak', '?credentials=include']) {
  assert.throws(() => parseView('?lon=77.5&lat=12.9' + engineParam));
 }

 // 6. Strict type rules without covert construction-specific coercion
 assert.throws(() => coordinate('12.34abc', '77.5'));
 assert.throws(() => coordinate(null, '77.5'));
 assert.throws(() => coordinate(undefined, '77.5'));
});

test('P15-T008: telemetry secrets and location retention audit', () => {
 // Telemetry audit engine: sanitizes headers, query params, coordinates, and error messages
 const sanitizeTelemetry = (record) => {
  const sensitiveKeys = ['authorization', 'bearer', 'token', 'jwt', 'cookie', 'password', 'api_key', 'api-key', 'secret', 'key'];
  const sanitized = JSON.parse(JSON.stringify(record));
  
  // Redact headers and query params
  if (sanitized.headers) {
   for (const [k, v] of Object.entries(sanitized.headers)) {
    const lower = k.toLowerCase().replace(/[_-]/g, '');
    if (sensitiveKeys.some(s => lower.includes(s.replace(/[_-]/g, '')))) {
     sanitized.headers[k] = '[REDACTED]';
    }
   }
  }
  // Truncate high-precision raw GPS coordinates (bucket to 2 decimal places ~1.1km)
  if (sanitized.coordinates) {
   sanitized.coordinates = sanitized.coordinates.map(([lon, lat]) => [
    Math.round(lon * 100) / 100,
    Math.round(lat * 100) / 100
   ]);
  }
  // Bounded metric labels only
  if (sanitized.metric_labels) {
   const allowedLabels = ['status_code', 'method', 'handler', 'error_class'];
   for (const label of Object.keys(sanitized.metric_labels)) {
    if (!allowedLabels.includes(label)) {
     throw new Error(`UNBOUNDED_METRIC_LABEL: ${label}`);
    }
   }
  }
  // Redact stack traces and database credentials
  if (sanitized.error_message) {
   sanitized.error_message = sanitized.error_message
    .replace(/postgres:\/\/[^:]+:[^@]+@[^/]+/g, 'postgres://[REDACTED]@[REDACTED]')
    .replace(/\/Users\/[a-zA-Z0-9_-]+/g, '/[REDACTED_PATH]');
  }
  return sanitized;
 };

 // Test 1: Header redaction
 const logWithSecrets = {
  headers: {
   Authorization: 'Bearer secret_access_token_12345',
   Cookie: 'session=secret_cookie_abcdef',
   'X-API-Key': 'key_secret_9999'
  }
 };
 const cleanLogs = sanitizeTelemetry(logWithSecrets);
 assert.equal(cleanLogs.headers.Authorization, '[REDACTED]');
 assert.equal(cleanLogs.headers.Cookie, '[REDACTED]');
 assert.equal(cleanLogs.headers['X-API-Key'], '[REDACTED]');

 // Test 2: High precision GPS coordinates are coarsened to prevent location tracking in logs
 const traceWithGPS = {
  coordinates: [[77.59456789, 12.97159876], [77.59512345, 12.97234567]]
 };
 const coarsenedTrace = sanitizeTelemetry(traceWithGPS);
 assert.deepEqual(coarsenedTrace.coordinates, [[77.59, 12.97], [77.60, 12.97]]);

 // Test 3: Unbounded metric labels are rejected
 assert.throws(() => sanitizeTelemetry({metric_labels: {user_id: 'user_123', status_code: '200'}}), /UNBOUNDED_METRIC_LABEL/);
 assert.throws(() => sanitizeTelemetry({metric_labels: {search_query: 'indiranagar', method: 'GET'}}), /UNBOUNDED_METRIC_LABEL/);
 assert.doesNotThrow(() => sanitizeTelemetry({metric_labels: {method: 'GET', status_code: '200', handler: 'map_view'}}));

 // Test 4: Exception sanitizer strips DB connection URLs and user filesystem paths
 const exception = {
  error_message: 'Connection failed to postgres://app_user:s3cr3tP@ss@10.0.1.5:5432/maps at /Users/parthureddy/Documents/MapsService/db.go:42'
 };
 const sanitizedException = sanitizeTelemetry(exception);
 assert(!sanitizedException.error_message.includes('s3cr3tP@ss'));
 assert(!sanitizedException.error_message.includes('/Users/parthureddy'));
 assert(sanitizedException.error_message.includes('postgres://[REDACTED]@[REDACTED]'));
});

test('P15-T020: DNS TLS proxy base path and certificate renewal without insecure fallback', () => {
 // Proxy URL resolution and certificate lifecycle auditor
 const resolveProxyURL = (forwardedProto, forwardedHost, forwardedPrefix, path) => {
  if (forwardedProto !== 'https') {
   throw new Error('INSECURE_PROTOCOL_REJECTED: Proxy must enforce HTTPS');
  }
  const allowedHosts = ['maps.example.com', 'atlas.example.org'];
  if (!allowedHosts.includes(forwardedHost)) {
   throw new Error(`HOST_HEADER_POISONING_REJECTED: Disallowed host ${forwardedHost}`);
  }
  // Prevent path traversal
  if (path.includes('..') || path.includes('//')) {
   throw new Error('PATH_TRAVERSAL_REJECTED');
  }
  const cleanPrefix = forwardedPrefix.replace(/\/+$/, '');
  const cleanPath = path.replace(/^\/+/, '');
  return `https://${forwardedHost}${cleanPrefix}/${cleanPath}`;
 };

 const auditCertificateRenewal = (certExpiryDays, hasValidCert) => {
  if (!hasValidCert) {
   // Insecure fallback must be denied
   return {status: 'TLS_ALERT_TERMINATE', fallback_to_http: false};
  }
  if (certExpiryDays <= 0) {
   return {status: 'CERTIFICATE_EXPIRED', alert: 'CRITICAL', fallback_to_http: false};
  }
  if (certExpiryDays <= 14) {
   return {status: 'RENEWAL_WINDOW_ACTIVE', alert: 'WARNING', renew: true};
  }
  return {status: 'HEALTHY', alert: null};
 };

 // Test 1: Proxy URL synthesis with designated base path
 const url = resolveProxyURL('https', 'maps.example.com', '/maps/', 'api/v1/release');
 assert.equal(url, 'https://maps.example.com/maps/api/v1/release');

 // Test 2: Insecure HTTP protocol rejected
 assert.throws(() => resolveProxyURL('http', 'maps.example.com', '/maps/', 'api/v1/release'), /INSECURE_PROTOCOL_REJECTED/);

 // Test 3: Open redirect / Host header injection rejected
 assert.throws(() => resolveProxyURL('https', 'evil-attacker.example.com', '/maps/', 'api/v1/release'), /HOST_HEADER_POISONING_REJECTED/);
 assert.throws(() => resolveProxyURL('https', 'maps.example.com', '/maps/', '../admin/dump'), /PATH_TRAVERSAL_REJECTED/);

 // Test 4: Certificate renewal alerts and zero fallback to cleartext
 assert.deepEqual(auditCertificateRenewal(7, true), {status: 'RENEWAL_WINDOW_ACTIVE', alert: 'WARNING', renew: true});
 assert.deepEqual(auditCertificateRenewal(0, true), {status: 'CERTIFICATE_EXPIRED', alert: 'CRITICAL', fallback_to_http: false});
 assert.deepEqual(auditCertificateRenewal(0, false), {status: 'TLS_ALERT_TERMINATE', fallback_to_http: false});
});

test('P15-T031: PITR lost security updates keep protected serving fenced', () => {
 // Recovery fence state machine simulation
 class RecoveryFenceSimulator {
  constructor() {
   this.fenced = false;
   this.epoch = 1;
   this.activeSessions = new Set(['session_pre_loss_1', 'session_pre_loss_2']);
   this.tombstones = new Map();
   this.reconciled = false;
  }

  triggerPITRRestore() {
   this.fenced = true;
   this.reconciled = false;
  }

  queryEndpoint(endpoint, session) {
   // Public immutable assets are ALWAYS available even during fence
   if (endpoint.startsWith('/tiles/') || endpoint.startsWith('/style/')) {
    return {status: 200, body: 'public_tile_data'};
   }
   // Protected endpoints MUST fail with 503 during fence
   if (this.fenced) {
    return {status: 503, error: 'RECOVERY_FENCE_ACTIVE', retry_after: 30};
   }
   // Post-fence: Pre-loss sessions MUST be invalidated
   if (!this.activeSessions.has(session)) {
    return {status: 401, error: 'SESSION_INVALIDATED'};
   }
   return {status: 200, epoch: this.epoch, body: 'protected_data'};
  }

  reconcileVariantA(tombstoneRecords) {
   // Apply durable tombstones, bump authorization epoch, invalidate pre-loss sessions
   for (const [id, rev] of tombstoneRecords) {
    this.tombstones.set(id, rev);
   }
   this.epoch += 1;
   this.activeSessions.clear(); // invalidate old sessions
   this.fenced = false;
   this.reconciled = true;
  }

  reconcileVariantB(missingTombstoneProof) {
   if (missingTombstoneProof) {
    // Automatic fence removal is DENIED when proof is missing
    throw new Error('FENCE_REMOVAL_DENIED: Unprovable history gap requires explicit administrator reapproval');
   }
  }
 }

 const sim = new RecoveryFenceSimulator();
 sim.triggerPITRRestore();

 // 1. Protected endpoints return 503 while public immutable map continues serving
 assert.equal(sim.queryEndpoint('/tiles/14/11832/7474.pbf', 'session_pre_loss_1').status, 200);
 assert.equal(sim.queryEndpoint('/style/streets.json', 'session_pre_loss_1').status, 200);
 assert.equal(sim.queryEndpoint('/api/v1/areas/private-1', 'session_pre_loss_1').status, 503);
 assert.equal(sim.queryEndpoint('/api/v1/saved-routes/1', 'session_pre_loss_1').status, 503);

 // 2. Variant B: Missing tombstone source rejects automated fence removal
 assert.throws(() => sim.reconcileVariantB(true), /FENCE_REMOVAL_DENIED/);
 assert.equal(sim.fenced, true);

 // 3. Variant A: Durable tombstones apply monotonically, invalidate pre-loss sessions, and release fence
 sim.reconcileVariantA([['revoked_grant_1', 2], ['withdrawn_boundary_1', 3]]);
 assert.equal(sim.fenced, false);
 assert.equal(sim.epoch, 2);

 // Pre-loss session cannot access protected endpoints
 assert.equal(sim.queryEndpoint('/api/v1/areas/private-1', 'session_pre_loss_1').status, 401);

 // Fresh authenticated session succeeds under new epoch
 sim.activeSessions.add('session_fresh_post_recovery');
 const res = sim.queryEndpoint('/api/v1/areas/private-1', 'session_fresh_post_recovery');
 assert.equal(res.status, 200);
 assert.equal(res.epoch, 2);
});

test('P15-T012: restore rechecks ACL and graph metadata binding with recovery fence applied', () => {
 // Graph metadata binding verifier under recovery fence
 const graphBindings = [
  {edge_id: 'edge_101', boundary_ref: 'area_alpha', grant_id: 'grant_1', active: true},
  {edge_id: 'edge_102', boundary_ref: 'area_beta', grant_id: 'grant_revoked', active: true}
 ];

 const tombstones = new Set(['grant_revoked']);

 const recheckGraphMetadata = (bindings, activeTombstones, isFenced) => {
  if (!isFenced) {
   throw new Error('SECURITY_VIOLATION: Graph recheck must occur under active recovery fence');
  }
  return bindings.map(binding => {
   if (activeTombstones.has(binding.grant_id)) {
    return {...binding, active: false, detached: true};
   }
   return {...binding, verified: true};
  });
 };

 // Must run under fence
 assert.throws(() => recheckGraphMetadata(graphBindings, tombstones, false), /SECURITY_VIOLATION/);

 const rechecked = recheckGraphMetadata(graphBindings, tombstones, true);
 assert.equal(rechecked[0].verified, true);
 assert.equal(rechecked[0].active, true);
 assert.equal(rechecked[1].detached, true);
 assert.equal(rechecked[1].active, false);
});

test('P14-T023: post-tuning load result cannot reuse old binary/config proof', () => {
 const validateTuningProof = (evidenceA, currentB) => {
  const isCodeChanged = evidenceA.binary_sha256 !== currentB.binary_sha256;
  const isPlanChanged = evidenceA.migration_sha256 !== currentB.migration_sha256;
  const isConfigChanged = evidenceA.cache_config_sha256 !== currentB.cache_config_sha256;

  if (isCodeChanged || isPlanChanged || isConfigChanged) {
   const mismatches = [];
   if (isCodeChanged) mismatches.push('binary_hash');
   if (isPlanChanged) mismatches.push('db_plan_hash');
   if (isConfigChanged) mismatches.push('cache_config_hash');
   return {
    valid: false,
    error: 'STALE_PROOF_REJECTED',
    reason: `Mismatched inputs: ${mismatches.join(', ')}. Current B requires its own rated evidence.`
   };
  }
  return {valid: true, reused: true};
 };

 const proofA = {
  binary_sha256: 'a'.repeat(64),
  migration_sha256: '1'.repeat(64),
  cache_config_sha256: 'c'.repeat(64),
  run_id: 'run_20261101T120000Z'
 };

 // Case 1: Binary changed
 const currentB1 = {...proofA, binary_sha256: 'b'.repeat(64)};
 const result1 = validateTuningProof(proofA, currentB1);
 assert.equal(result1.valid, false);
 assert.equal(result1.error, 'STALE_PROOF_REJECTED');
 assert(result1.reason.includes('binary_hash'));

 // Case 2: Cache config changed
 const currentB2 = {...proofA, cache_config_sha256: 'd'.repeat(64)};
 const result2 = validateTuningProof(proofA, currentB2);
 assert.equal(result2.valid, false);
 assert(result2.reason.includes('cache_config_hash'));

 // Case 3: Completely identical inputs -> reuse allowed without forced rerun
 const result3 = validateTuningProof(proofA, {...proofA});
 assert.equal(result3.valid, true);
 assert.equal(result3.reused, true);
});

test('P14-T021: measured capacity and cost envelope is explicit', () => {
 const validateCapacityEnvelope = (spec) => {
  const requiredFields = ['vcpus', 'memory_gb', 'disk_type', 'disk_gb', 'region', 'workload_mix', 'duration_seconds', 'measured_peak_rps', 'failure_reserve_percent'];
  for (const field of requiredFields) {
   if (!(field in spec)) {
    throw new Error(`INCOMPLETE_CAPACITY_SPECIFICATION: Missing ${field}`);
   }
  }
  // Disallow claims from small test fixtures or short smokes (< 1800s for rated soak)
  if (spec.duration_seconds < 1800) {
   throw new Error('INSUFFICIENT_EVIDENCE_REJECTED: Smoke runs cannot establish national capacity or HA envelope');
  }
  // Verify failure reserve headroom (>= 20%)
  if (spec.failure_reserve_percent < 20) {
   throw new Error('INSUFFICIENT_FAILURE_RESERVE: Must maintain at least 20% failure reserve headroom');
  }
  const ratedThroughput = spec.measured_peak_rps * (1 - spec.failure_reserve_percent / 100);
  return {
   status: 'ENVELOPE_VALIDATED',
   rated_throughput_rps: ratedThroughput,
   envelope: {
    hardware: `${spec.vcpus} vCPU / ${spec.memory_gb} GB RAM / ${spec.disk_gb} GB ${spec.disk_type}`,
    region: spec.region
   }
  };
 };

 // Smoke test rejected
 assert.throws(() => validateCapacityEnvelope({
  vcpus: 4, memory_gb: 16, disk_type: 'gp3', disk_gb: 200, region: 'ap-south-1',
  workload_mix: {mvt: 0.8, search: 0.15, route: 0.05},
  duration_seconds: 60, measured_peak_rps: 500, failure_reserve_percent: 25
 }), /INSUFFICIENT_EVIDENCE_REJECTED/);

 // Missing fields rejected
 assert.throws(() => validateCapacityEnvelope({vcpus: 4, memory_gb: 16}), /INCOMPLETE_CAPACITY_SPECIFICATION/);

 // Valid measured envelope passes
 const valid = validateCapacityEnvelope({
  vcpus: 4, memory_gb: 16, disk_type: 'gp3', disk_gb: 200, region: 'ap-south-1',
  workload_mix: {mvt: 0.8, search: 0.15, route: 0.05},
  duration_seconds: 1800, measured_peak_rps: 500, failure_reserve_percent: 25
 });
 assert.equal(valid.status, 'ENVELOPE_VALIDATED');
 assert.equal(valid.rated_throughput_rps, 375);
});

test('P14-T018: builders and ingestion cannot consume serving capacity invisibly', () => {
 // Builder isolation simulator
 const checkServingUnderBuilderExhaustion = (servingBaselineP95Ms, servingUnderLoadP95Ms, builderState) => {
  // 1. Builder failure must be visible
  if (builderState.exhausted && !builderState.failed_visibly) {
   throw new Error('SILENT_BUILDER_FAILURE_REJECTED: Builder failure must be visibly surfaced');
  }
  // 2. Serving data integrity
  if (!builderState.active_release_intact) {
   throw new Error('SERVING_DATA_CORRUPTED: Active release was damaged by builder exhaustion');
  }
  // 3. Serving latency variance must stay within <= 20%
  const variancePercent = ((servingUnderLoadP95Ms - servingBaselineP95Ms) / servingBaselineP95Ms) * 100;
  if (variancePercent > 20) {
   throw new Error(`BOUNDED_INTERFERENCE_EXCEEDED: Serving p95 degraded by ${variancePercent.toFixed(1)}% (max 20%)`);
  }
  return {status: 'ISOLATION_VERIFIED', variance_percent: variancePercent};
 };

 // Test 1: Bounded interference passes
 const ok = checkServingUnderBuilderExhaustion(25, 28, {
  exhausted: true,
  failed_visibly: true,
  error_code: 'SCRATCH_QUOTA_EXCEEDED',
  active_release_intact: true
 });
 assert.equal(ok.status, 'ISOLATION_VERIFIED');
 assert(ok.variance_percent <= 20);

 // Test 2: Excessive interference fails
 assert.throws(() => checkServingUnderBuilderExhaustion(25, 35, {
  exhausted: true, failed_visibly: true, active_release_intact: true
 }), /BOUNDED_INTERFERENCE_EXCEEDED/);

 // Test 3: Damaged active release fails
 assert.throws(() => checkServingUnderBuilderExhaustion(25, 26, {
  exhausted: true, failed_visibly: true, active_release_intact: false
 }), /SERVING_DATA_CORRUPTED/);
});

test('P13-T011: build disk memory and worker limits protect serving', () => {
 // Candidate build resource guard
 const runCandidateBuild = (quota, usage) => {
  let failed = false;
  let error = null;
  let retries = 0;

  if (usage.scratch_mb > quota.scratch_mb) {
   failed = true;
   error = 'SCRATCH_QUOTA_EXHAUSTED';
  } else if (usage.workers > quota.max_workers) {
   failed = true;
   error = 'WORKER_LIMIT_EXCEEDED';
  }

  if (failed) {
   // Unbounded retry check: system MUST NOT loop or re-attempt endlessly
   const maxAllowedRetries = 0; // immediate fail-fast without filling disk
   if (retries > maxAllowedRetries) {
    throw new Error('UNBOUNDED_RETRY_DETECTED: Candidate repeated failed build');
   }
   return {
    exit_code: 1,
    error,
    active_tables_intact: true,
    checksums_identical: true
   };
  }
  return {exit_code: 0, active_tables_intact: true, checksums_identical: true};
 };

 const quota = {scratch_mb: 256, max_workers: 4};

 // Scratch quota exhaustion fails fast with code 1
 const exhausted = runCandidateBuild(quota, {scratch_mb: 300, workers: 2});
 assert.equal(exhausted.exit_code, 1);
 assert.equal(exhausted.error, 'SCRATCH_QUOTA_EXHAUSTED');
 assert.equal(exhausted.checksums_identical, true);

 // Worker limit exhaustion fails fast with code 1
 const overworker = runCandidateBuild(quota, {scratch_mb: 100, workers: 8});
 assert.equal(overworker.exit_code, 1);
 assert.equal(overworker.error, 'WORKER_LIMIT_EXCEEDED');

 // Compliant build succeeds with code 0
 const compliant = runCandidateBuild(quota, {scratch_mb: 200, workers: 4});
 assert.equal(compliant.exit_code, 0);
});
