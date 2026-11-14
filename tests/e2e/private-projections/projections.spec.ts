import {test as base,expect,type Page,type Route} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {PNG} from 'pngjs';

const url=process.env.MAPS_PRIVATE_PROJECTIONS_URL!;
const id='00000000-0000-4000-8000-000000000701',other='00000000-0000-4000-8000-000000000702';
const canary='PRIVATE_PROJECTION_CANARY',draft='{"exact":0.12345678901234567890123456789,"html":"<script>PRIVATE_DRAFT_CANARY</script>","__proto__":false}';
const directionRows=JSON.parse(await readFile(new URL('../../fixtures/savedroutes/native-directions.json',import.meta.url),'utf8'));
const first=directionRows[0],direction=first.body.routes[0];
const path=JSON.stringify({schema_version:1,selection:{set_id:first.body.id,selected_alternative:0,coverage_snapshot:first.body.coverage_snapshot,coverage_source_release_id:first.body.coverage_source_release_id,profile_gate:first.body.profile_gate},options:{profile:first.request.profile},direction});
const saved={id,revision:1,name:canary,state:'active',path_revision:1,annotations:[{id:other,revision:1,path_revision:1,scope:{kind:'whole_route'},anchors:[],record_json:JSON.stringify({schema_version:1,subject_kind:'saved_route',subject_id:id,subject_revision:'1',attributes:{note:canary}})}],path_json:path,path_sha256:createHash('sha256').update(path).digest('hex')};
const areaDocument=JSON.stringify({name:canary,attributes:{note:canary},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}}).replace('"attributes":{','"attributes":{"decimal":0.12345678901234567890123456789,');
const savedArea={id,revision:1,lifecycle:'active',etag:`"area:${id}:1"`,document_json:areaDocument,document_sha256:createHash('sha256').update(areaDocument).digest('hex'),metadata_json:JSON.stringify({attributes:{note:canary}}),summary:{shape_sha256:'sha256:'+'a'.repeat(64),coverage_snapshot:'sha256:'+'b'.repeat(64),area_m2:10,perimeter_m:20,parts:1,holes:0,vertices:4}};
const edge={edge_id:'18446744073709551615',segment_id:'segment-a',road_id:other,forward:true,carriageway:'north',level:0,node_ids:['a','b'],geometry:[[77.6,12.974],[77.606,12.98]]};
const roadDocument=JSON.stringify({schema_version:1,graph_release:'graph',profile_release:'profile',catalog_sha256:'a'.repeat(64),state:'matched',selection:{road_id:other,scope:'interval',direction:'selected',method:'selected_edges',confidence_permille:1000,spans:[{edge_id:edge.edge_id,from_ppm:0,to_ppm:1000000}],anchors:edge.geometry},bindings:[{edge_id:edge.edge_id,from_ppm:0,to_ppm:1000000,edge}]});
const savedRoad={id,revision:1,etag:`"road:${id}:1"`,document_json:roadDocument,document_sha256:createHash('sha256').update(roadDocument).digest('hex')};
function overlayCollection(actor=id,revision=1){return {type:'FeatureCollection',features:actor===other?[]:[{type:'Feature',id,properties:{id,revision,document_sha256:'a'.repeat(64),name:canary},geometry:JSON.parse(areaDocument).geometry}]};}
const test=base.extend<{audit:void}>({audit:[async({page},use,info)=>{
 const errors:string[]=[],diagnostics:string[]=[],requests:{path:string;method:string}[]=[];
 page.on('pageerror',()=>errors.push('pageerror'));
 page.on('console',message=>{if(message.type()==='info')diagnostics.push(message.text());});
 page.on('request',request=>{const u=new URL(request.url());if(u.pathname.includes('/api/'))requests.push({path:u.pathname,method:request.method()});});
 await use();await info.attach('projection-diagnostics',{body:JSON.stringify({errors,diagnostics,requests},null,2),contentType:'application/json'});
 expect(errors).toEqual([]);expect(diagnostics.join('\n')).not.toContain(canary);expect(diagnostics.join('\n')).not.toContain('PRIVATE_DRAFT_CANARY');
 },{auto:true}]});
const postalRelease={release_id:id,boundary_release_id:other,country_iso:'IN',sources:[]};
function postalPoint(codes=['012345','234567'],complete=true){
 return {state:complete?(codes.length>1?'AMBIGUOUS_MATCH':codes.length===1?'MATCH':'COMPLETE_EMPTY'):'INCOMPLETE_DATASET',supported_coverage:true,dataset_complete:complete,ambiguous:codes.length>1,release:postalRelease,matches:codes.map(postal_code=>({country_iso:'IN',postal_code,on_boundary:true}))};
}
const replay=JSON.parse(await readFile(new URL('../../fixtures/workflows/replay.json',import.meta.url),'utf8')).responses;
async function fixture(page:Page,projection='inspection',realMap=true,restorePrivateView=false){
 const state={actor:id,authenticated:true,available:true,denied:false,withdrawn:false,malformed:false,paged:false,empty:false,cacheable:false,overlayRevision:1,overlayCalls:0,lookupPoints:[] as number[][],postalPoints:[] as number[][],discoveryCalls:[] as {q:string;cursor:string}[],saveFailure:false,mutations:[] as {actor:string;key:string;body:string}[]};
 await page.route('**/api/v1/**',async route=>{
  const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/auth/session')){await route.fulfill({json:{available:state.available,authenticated:state.authenticated,mfa:true,...(state.authenticated?{subject:state.actor,csrf:'a'.repeat(43),expires_at:'2099-01-01T00:00:00Z'}:{})}});return;}
  if(path.endsWith('/auth/logout')){state.authenticated=false;await route.fulfill({status:204});return;}
  if(path.endsWith('/api/v1/saved-routes')&&route.request().method()==='POST'){state.mutations.push({actor:state.actor,key:route.request().headers()['idempotency-key'],body:route.request().postData()!});if(state.saveFailure){await route.abort('connectionreset');return;}await route.fulfill({json:{resource_id:id,event_id:other,revision:1}});return;}
  if(path.includes('/api/v1/areas/overlay/')){state.overlayCalls++;await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{headers:{'Cache-Control':'private, no-store','Content-Type':'application/geo+json'},body:JSON.stringify(overlayCollection(state.actor,state.overlayRevision))});return;}
  if(path.endsWith('/api/v1/search/resources')){
   const query=new URL(route.request().url()).searchParams;state.discoveryCalls.push({q:query.get('q')??'',cursor:query.get('cursor')??''});const item=(ref=id)=>({id:ref,kind:'area',revision:1,label:state.actor===other?'Current account area':`<script>${canary}</script> & ಕನ್ನಡ`});
   const items=state.empty?[]:state.malformed?[item(),item()]:state.paged?(query.has('cursor')?[item(other)]:Array.from({length:20},(_,i)=>item(`00000000-0000-4000-8000-${String(710+i).padStart(12,'0')}`))):[item(state.actor===other?other:id)];
   await route.fulfill(state.denied?{status:403,body:'refused'}:{headers:{'Cache-Control':state.cacheable?'public, max-age=60':'private, no-store','Content-Type':'application/json'},json:{items,...(state.paged&&!query.has('cursor')&&!state.empty?{next_cursor:'owned_cursor_'+state.discoveryCalls.length}:{})}});return;
  }
  if(path.endsWith('/api/v1/search')){await route.fulfill({json:replay['/api/v1/search?q=lonlat%3A77.608%2C12.97'].body});return;}
  if(path.endsWith('/api/v1/reverse')){const value=structuredClone(replay['/api/v1/features/osm:node:9102'].body);value.features=[];await route.fulfill({json:value});return;}
  if(path.endsWith('/api/v1/countries/IN/postal-codes/at-point')){
   const query=new URL(route.request().url()).searchParams;
   state.postalPoints.push([Number(query.get('lon')),Number(query.get('lat'))]);
   await route.fulfill({json:postalPoint()});return;
  }
  if(path.endsWith('/api/v1/areas/at-point')){
   const q=new URL(route.request().url()).searchParams;state.lookupPoints.push([Number(q.get('lon')),Number(q.get('lat'))]);
   const ref=(n:number)=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
   const items=state.empty?[]:state.paged?(q.has('after')?[{id:ref(730),revision:1}]:Array.from({length:20},(_,i)=>({id:ref(710+i),revision:1}))):state.actor===other?[{id:other,revision:1}]:[{id,revision:1},{id:other,revision:1}];
   await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{headers:{'Cache-Control':state.cacheable?'public, max-age=60':'private, no-store'},json:state.malformed?{items:[{id,revision:1},{id,revision:1}]}:{items,...(state.paged&&!q.has('after')&&!state.empty?{next_after:ref(729)}:{})}});return;
  }
  if(path.includes('/inspection/')){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:{target:'areas/'+id+'/1',effective_at:'2026-11-03T00:00:00Z',truncated:false,items:state.withdrawn?[]:[{id,revision:1,document_json:JSON.stringify({subject_kind:'custom_area',subject_id:id,subject_revision:'1',attributes:{note:canary}}),matches:[]}]}});return;}
  if(path.endsWith('/saved-routes/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:saved});return;}
  if(path.endsWith('/roads/sections/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:savedRoad});return;}
  if(path.endsWith('/roads/catalog')){await route.fulfill(state.denied?{status:403,body:'refused'}:{json:{items:[{id:other,label:canary}]}});return;}
  if(path.endsWith('/roads/catalog/'+other)){await route.fulfill(state.denied?{status:403,body:'refused'}:{json:{road_id:other,graph_release:'graph',profile_release:'profile',catalog_sha256:'a'.repeat(64),edges:[edge]}});return;}
  if(path.endsWith('/roads/preview')){await route.fulfill(state.denied?{status:403,body:'refused'}:{json:{document_json:roadDocument,document_sha256:savedRoad.document_sha256}});return;}
  if(path.endsWith('/roads/sections')&&route.request().method()==='POST'){state.mutations.push({actor:state.actor,key:route.request().headers()['idempotency-key'],body:route.request().postData()!});if(state.saveFailure){await route.abort('connectionreset');return;}await route.fulfill(state.denied?{status:403,body:'refused'}:{json:{resource_id:id,event_id:other,revision:1}});return;}
  if(path.endsWith('/api/v1/areas/'+id+'/export')){await route.fulfill(state.denied?{status:403,body:'refused'.repeat(6000)}:{headers:{'Cache-Control':'private, no-store','Content-Type':'application/json','ETag':savedArea.etag,'Content-Disposition':`attachment; filename="area-${id}.json"`},body:`{"format":"maps-area-v1","crs":"EPSG:4326","document":${areaDocument}}`});return;}
  if(path.endsWith('/api/v1/areas/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:savedArea});return;}
  if(path.endsWith('/api/v1/areas')){await route.fulfill({json:{items:[{id,revision:1}]}});return;}
  if(path.endsWith('/metadata/areas/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:state.malformed?{}:{items:[]}});return;}
  await route.fulfill({status:404,json:{code:'RESOURCE_UNAVAILABLE'}});
 });
 await page.goto(url+(restorePrivateView?'#':'?')+'projection='+projection+(realMap?'&map=1':''));await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();if(realMap)await expect(page.getByRole('status',{name:'Projection map status'})).toHaveText('Map ready.',{timeout:20000});return state;
}
async function inspect(page:Page){await page.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(page.getByRole('article',{name:'Inspected metadata '+id,exact:true})).toContainText(canary);}
async function route(page:Page){await page.getByLabel('Saved route reference',{exact:true}).fill(id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText(canary);}
async function roadPreview(page:Page){await page.getByRole('button',{name:'Open road selector',exact:true}).click();await page.getByRole('button',{name:'Refresh roads',exact:true}).click();await page.getByLabel('Road catalogue',{exact:true}).selectOption(other);await page.getByRole('button',{name:'Load road',exact:true}).click();await page.getByRole('button',{name:'Add directed interval',exact:true}).click();await page.getByRole('button',{name:'Preview road selection',exact:true}).click();await expect(page.getByLabel('Road selection result',{exact:true})).toBeVisible();}
async function refusedRoadReopen(page:Page){const logged=page.waitForEvent('console',{predicate:m=>m.text().includes('\"operation\":\"road_section\"')&&m.text().includes('\"stage\":\"reopen\"')});await page.getByRole('button',{name:'Open road selector',exact:true}).click();await logged;await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);}

test('road direct denial hides catalogue selection and both rendered sources before parsing the refusal',async({page,audit})=>{
 const state=await fixture(page,'road');await roadPreview(page);await expect.poll(()=>sourceFeatures(page,'loaded-road-feature')).toBe(1);await expect.poll(()=>sourceFeatures(page,'road-section-selection')).toBe(1);await expect.poll(()=>coloredPixels(page,[192,77,22])).toBeGreaterThan(20);await page.getByRole('button',{name:'Switch fixture map style'}).click();await expect.poll(()=>coloredPixels(page,[192,77,22])).toBeGreaterThan(20);
 state.denied=true;await page.getByRole('button',{name:'Save road section',exact:true}).click();await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'loaded-road-feature')).toBe(0);await expect.poll(()=>sourceFeatures(page,'road-section-selection')).toBe(0);
 await refusedRoadReopen(page);state.denied=false;await page.getByRole('button',{name:'Open road selector',exact:true}).click();await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toBeEnabled();await page.getByRole('button',{name:'Retry same road save',exact:true}).click();await expect(page.getByLabel('Road selection result',{exact:true})).toContainText('Private section '+id);expect(state.mutations).toHaveLength(2);expect(state.mutations[1]).toEqual(state.mutations[0]);
});
test('road uncertain save hides offline and resumes exact command only after same-account catalogue verification',async({page,audit})=>{
 const state=await fixture(page,'road',false);await roadPreview(page);state.saveFailure=true;await page.getByRole('button',{name:'Save road section',exact:true}).click();await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toBeEnabled();const original={...state.mutations[0]};await page.context().setOffline(true);await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);await page.context().setOffline(false);await expect(page.getByRole('button',{name:'Open road selector',exact:true})).toBeEnabled();state.denied=true;await refusedRoadReopen(page);state.denied=false;state.saveFailure=false;await page.getByRole('button',{name:'Open road selector',exact:true}).click();await page.getByRole('button',{name:'Retry same road save',exact:true}).click();await expect(page.getByLabel('Road selection result',{exact:true})).toContainText('Private section '+id);expect(state.mutations).toEqual([original,original]);
});

test('road account changes discard uncertain commands and fence a delayed acknowledgement',async({page,audit})=>{
 const state=await fixture(page,'road',false);await roadPreview(page);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);let original='';
 await page.route('**/api/v1/roads/sections',async r=>{original=r.request().headers()['idempotency-key'];captured();await held;try{await r.fulfill({json:{resource_id:id,event_id:other,revision:1}});}catch{/* retired account request */}});
 await page.getByRole('button',{name:'Save road section',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);release();await page.unroute('**/api/v1/roads/sections');await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toHaveCount(0);
 await roadPreview(page);state.saveFailure=true;await page.getByRole('button',{name:'Save road section',exact:true}).click();await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toBeEnabled();expect(state.mutations[0].key).not.toBe(original);await page.context().setOffline(true);await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);state.actor=id;await page.context().setOffline(false);await expect(page.getByRole('button',{name:'Open road selector',exact:true})).toBeEnabled();await page.getByRole('button',{name:'Open road selector',exact:true}).click();await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toHaveCount(0);await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveValue('');
 await page.getByRole('button',{name:'Refresh roads',exact:true}).click();await page.getByLabel('Road catalogue',{exact:true}).selectOption(other);await page.getByRole('button',{name:'Load road',exact:true}).click();await page.getByRole('button',{name:'Add directed interval',exact:true}).click();await page.getByRole('button',{name:'Preview road selection',exact:true}).click();await page.getByRole('button',{name:'Save road section',exact:true}).click();await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toBeEnabled();await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect(page.getByRole('button',{name:'Discard uncertain road save',exact:true})).toHaveCount(0);
});
test('unsaved road catalogue and preview are revalidated and mismatched saved pins never render',async({page,audit})=>{
 const state=await fixture(page,'road');await roadPreview(page);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'loaded-road-feature')).toBe(0);state.denied=false;await roadPreview(page);
 const document_json=roadDocument.replace('"graph_release":"graph"','"graph_release":"wrong-graph"');await page.route('**/api/v1/roads/sections/'+id,r=>r.fulfill({json:{...savedRoad,document_json,document_sha256:createHash('sha256').update(document_json).digest('hex')}}));await page.getByRole('button',{name:'Save road section',exact:true}).click();await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toBeEnabled();await expect(page.getByLabel('Road selection result',{exact:true})).not.toContainText('Private section');await page.getByRole('button',{name:'Discard uncertain road save',exact:true}).click();await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Retry same road save',exact:true})).toHaveCount(0);
});

test('route save discards the previous account command and fences its delayed acknowledgement',async({page,audit})=>{
 const state=await fixture(page,'save',false);const name=page.getByLabel('New saved route name',{exact:true});await name.fill(canary);
 let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);let previous:{key:string;body:string}|null=null;
 await page.route('**/api/v1/saved-routes',async request=>{previous={key:request.request().headers()['idempotency-key'],body:request.request().postData()!};captured();await held;try{await request.fulfill({json:{resource_id:id,event_id:other,revision:1}});}catch{/* cancelled old-account transport */}});
 await page.getByRole('button',{name:'Save selected route',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(name).toHaveCount(0);release();await page.unroute('**/api/v1/saved-routes');
 await expect(name).toHaveCount(0);await expect(page.getByLabel('Saved route callback count')).toHaveText('0');await expect(page.getByRole('status',{name:'Selected route save status'})).not.toContainText(canary);
 await page.getByRole('button',{name:'Check route save access'}).click();await expect(name).toHaveValue('');await name.fill('New account route');await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByLabel('Saved route callback count')).toHaveText('1');
 expect(state.mutations).toHaveLength(1);expect(state.mutations[0].actor).toBe(other);expect(state.mutations[0].key).not.toBe(previous!.key);expect(state.mutations[0].body).not.toBe(previous!.body);expect(state.mutations[0].body).not.toContain(canary);
});
test('route save hides an uncertain command offline and retries its exact body and key for the same account',async({page,audit})=>{
 const state=await fixture(page,'save',false);state.saveFailure=true;const name=page.getByLabel('New saved route name',{exact:true});await name.fill(canary);await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByRole('button',{name:'Retry selected route save',exact:true})).toBeEnabled();expect(state.mutations).toHaveLength(1);const original={...state.mutations[0]};
 await page.context().setOffline(true);await expect(name).toHaveCount(0);await expect(page.getByRole('button',{name:'Check route save access'})).toBeDisabled();await page.context().setOffline(false);await expect(page.getByRole('button',{name:'Check route save access'})).toBeEnabled();await page.getByRole('button',{name:'Check route save access'}).click();await expect(name).toHaveValue(canary);await expect(name).toBeDisabled();
 state.saveFailure=false;await page.getByRole('button',{name:'Retry selected route save',exact:true}).click();await expect(page.getByLabel('Saved route callback count')).toHaveText('1');expect(state.mutations).toHaveLength(2);expect(state.mutations[1]).toEqual(original);
});
test('route save clears uncertain writes on sign-out and across an offline account change',async({page,audit})=>{
 const state=await fixture(page,'save',false);state.saveFailure=true;const name=page.getByLabel('New saved route name',{exact:true});await name.fill(canary);await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByRole('button',{name:'Retry selected route save',exact:true})).toBeEnabled();const original=state.mutations[0];
 await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect(name).toHaveCount(0);state.authenticated=true;await page.getByRole('button',{name:'Check fixture access'}).click();await page.getByRole('button',{name:'Check route save access'}).click();await expect(name).toHaveValue('');
 await name.fill('Second private draft');await page.context().setOffline(true);await expect(name).toHaveCount(0);state.actor=other;await page.context().setOffline(false);await expect(page.getByRole('button',{name:'Check route save access'})).toBeEnabled();await page.getByRole('button',{name:'Check route save access'}).click();await expect(name).toHaveValue('');state.saveFailure=false;await name.fill('New account command');await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByLabel('Saved route callback count')).toHaveText('1');expect(state.mutations).toHaveLength(2);expect(state.mutations[1].key).not.toBe(original.key);expect(state.mutations[1].body).not.toContain(canary);expect(state.mutations[1].body).not.toContain('Second private draft');
});

test('metadata inspection clears on sign-out and fences a delayed mock transport response',async({page,audit})=>{
 await fixture(page);await inspect(page);
 let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/inspection/**',async request=>{captured();await held;try{await request.fulfill({json:{target:'areas/'+id+'/1',effective_at:'2026-11-03T00:00:00Z',truncated:false,items:[{id,revision:1,document_json:JSON.stringify({attributes:{note:canary}}),matches:[]}]}});}catch{/* owned request was cancelled */}});
 await page.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await got;
 await page.getByRole('button',{name:'Sign out',exact:true}).click();release();await page.unrouteAll({behavior:'wait'});
 await expect(page.getByRole('article')).toHaveCount(0);await expect(page.getByRole('status',{name:'Metadata inspection status'})).toContainText('cleared after access changed');
 await expect(page.getByLabel('Public fixture')).toBeVisible();
});
test('metadata inspection refresh excludes withdrawn content and clears denied resource access',async({page,audit})=>{
 const state=await fixture(page);await inspect(page);state.withdrawn=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('article')).toHaveCount(0);state.withdrawn=false;await inspect(page);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('article')).toHaveCount(0);await expect(page.getByRole('status',{name:'Metadata inspection status'})).toContainText('cleared after access changed');
 await expect(page.getByLabel('Public fixture')).toBeVisible();
});
test('saved route resource revocation clears its identity path annotations and retained reference',async({page,audit})=>{
 const state=await fixture(page,'route');await route(page);await expect(page.getByRole('list',{name:'Saved path annotations'})).toContainText(canary);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Saved route identity',{exact:true})).toHaveCount(0);await expect(page.getByRole('list',{name:'Saved path annotations'})).toHaveCount(0);await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveCount(0);await expect(page.getByRole('status',{name:'Saved route status'})).toContainText('cleared after access changed');
 expect(await page.evaluate(()=>Object.keys(sessionStorage).filter(k=>k.startsWith('maps.route-ref.')))).toEqual([]);state.denied=false;await page.getByRole('button',{name:'Check saved route access'}).click();await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveValue('');
});
test('saved route actor switch clears the selection and fences a pending load',async({page,audit})=>{
 const state=await fixture(page,'route');await route(page);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/saved-routes/'+id,async request=>{captured();await held;try{await request.fulfill({json:saved});}catch{/* superseded by the real component's abort */}});
 await page.getByRole('button',{name:'Load saved route',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveCount(0);release();await page.unroute('**/api/v1/saved-routes/'+id);await expect(page.getByLabel('Saved route identity',{exact:true})).toHaveCount(0);await page.getByRole('button',{name:'Check saved route access'}).click();await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveValue('');
});
test('metadata draft stays hidden during access failure and resumes exact bytes only after a same-actor resource check',async({page,audit})=>{
 const state=await fixture(page,'editor');await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);
 const refused=async()=>{const logged=page.waitForEvent('console',{predicate:message=>message.text().includes('"stage":"reopen"')});await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await logged;await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);};
 await refused();state.denied=false;state.malformed=true;await refused();state.malformed=false;await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue(draft);
});
test('metadata actor switch drops the previous account private draft fields',async({page,audit})=>{
 const state=await fixture(page,'editor');await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await page.getByRole('button',{name:'New metadata record',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue('{}');
});
test('saved area discovery renders inert labels, follows bound pages and revalidates an unloaded result',async({page,audit})=>{
 const state=await fixture(page,'area',false),search=page.getByLabel('Saved area search',{exact:true}),select=page.getByLabel('Saved area',{exact:true});await search.fill('<script>&ಕನ್ನಡ');await page.getByRole('button',{name:'Find saved areas',exact:true}).click();await expect(select).toContainText(canary);expect(state.discoveryCalls.at(-1)).toEqual({q:'<script>&ಕನ್ನಡ',cursor:''});await expect(page.locator('main script')).toHaveCount(0);await expect(page.getByLabel('Saved area revision')).toHaveCount(0);
 state.paged=true;await search.fill('pages');await page.getByRole('button',{name:'Find saved areas',exact:true}).click();await expect(select.getByRole('option')).toHaveCount(21);const checks=Number(await page.getByLabel('Completed fixture access checks').textContent());await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Completed fixture access checks')).toHaveText(String(checks+1));await expect(select.getByRole('option')).toHaveCount(21);await page.getByRole('button',{name:'Next matching areas',exact:true}).click();await expect(select.getByRole('option')).toHaveCount(2);expect(state.discoveryCalls.at(-1)?.q).toBe('pages');expect(state.discoveryCalls.at(-1)?.cursor).toMatch(/^owned_cursor_[0-9]+$/);await search.fill('new query');await expect(page.getByRole('button',{name:'Next matching areas',exact:true})).toHaveCount(0);await page.getByRole('button',{name:'Find saved areas',exact:true}).click();expect(state.discoveryCalls.at(-1)).toEqual({q:'new query',cursor:''});
 state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(search).toHaveCount(0);await expect(select).toHaveCount(0);state.denied=false;await page.getByRole('button',{name:'Check saved area access',exact:true}).click();await expect(search).toHaveValue('');state.paged=false;state.malformed=true;await page.getByRole('button',{name:'Find saved areas',exact:true}).click();await expect(search).toHaveCount(0);await expect(page.getByLabel('Loaded private area draft')).toHaveText('');
});
test('saved area discovery cancels old account replies and clears private query before reopening',async({page,audit})=>{
 const state=await fixture(page,'area',false),search=page.getByLabel('Saved area search',{exact:true});await search.fill(canary);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/search/resources?**',async r=>{captured();await held;try{await r.fulfill({headers:{'Cache-Control':'private, no-store','Content-Type':'application/json'},json:{items:[{id,kind:'area',revision:1,label:canary}]}});}catch{/* retired account discovery */}});
 await page.getByRole('button',{name:'Find saved areas',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(search).toHaveCount(0);release();await page.unroute('**/api/v1/search/resources?**');await page.getByRole('button',{name:'Check saved area access',exact:true}).click();await expect(search).toHaveValue('');await expect(page.getByLabel('Saved area',{exact:true})).not.toContainText(canary);await page.getByRole('button',{name:'Find saved areas',exact:true}).click();await expect(page.getByLabel('Saved area',{exact:true})).toContainText('Current account area');await expect(page.getByLabel('Saved area',{exact:true})).not.toContainText(canary);
});
test('saved area export downloads exact committed bytes and refuses a denied current read',async({page,audit})=>{
 const state=await fixture(page,'area',false);await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(page.getByLabel('Saved area revision')).toBeVisible();
 const downloaded=page.waitForEvent('download');await page.getByRole('button',{name:'Download saved area JSON',exact:true}).click();const download=await downloaded;expect(download.suggestedFilename()).toBe(`area-${id}-r1.json`);const stream=await download.createReadStream();expect(stream).not.toBeNull();const chunks:Buffer[]=[];for await(const chunk of stream!)chunks.push(Buffer.from(chunk));const raw=Buffer.concat(chunks).toString('utf8');expect(raw).toBe(`{"format":"maps-area-v1","crs":"EPSG:4326","document":${areaDocument}}`);expect(raw).toContain('0.12345678901234567890123456789');
 let late=0;page.on('download',()=>late++);state.denied=true;await page.getByRole('button',{name:'Download saved area JSON',exact:true}).click();await expect(page.getByLabel('Saved area revision')).toHaveCount(0);await expect(page.getByLabel('Loaded private area draft')).toHaveText('');await expect(page.getByRole('button',{name:'Download saved area JSON',exact:true})).toHaveCount(0);expect(late).toBe(0);
});
test('person export job clears completion when the current result epoch changes',async({page,audit})=>{
 await fixture(page,'export-job',false);
 let state='queued',reads=0;
 const headers={'Cache-Control':'private, no-store'};
 await page.route('**/api/v1/resources/'+id+'/export-jobs',route=>{
  expect(route.request().method()).toBe('POST');
  state='queued';return route.fulfill({status:202,headers,json:{id:other,state}});
 });
 await page.route('**/api/v1/resource-jobs/'+other,route=>route.fulfill({headers,json:{id:other,state}}));
 await page.route('**/api/v1/resource-jobs/'+other+'/execute',route=>{
  expect(route.request().method()).toBe('POST');
  state='complete';return route.fulfill({headers,json:{state}});
 });
 await page.route('**/api/v1/resource-jobs/'+other+'/download',route=>{
  reads++;return route.fulfill({headers,json:{name:canary}});
 });
 for(const readResult of [false,true]){
  await page.getByRole('button',{name:'Create export request',exact:true}).click();
  await page.getByRole('button',{name:'Generate export',exact:true}).click();
  const read=page.getByRole('button',{name:'Read export result',exact:true});
  await expect(read).toBeEnabled();
  if(readResult){
   await read.click();
   await expect(page.getByLabel('Generated export JSON')).toHaveValue(JSON.stringify({name:canary}));
  }
  state='queued';
  await page.getByRole('button',{name:'Check fixture access',exact:true}).click();
  await expect(page.getByRole('status',{name:'Export job status'})).toContainText('Private export cleared');
  await expect(read).toHaveCount(0);
  await expect(page.getByLabel('Generated export JSON')).toHaveCount(0);
  await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
  expect(reads).toBe(readResult?1:0);
 }
});
test('saved area export fences a delayed attachment after an account change',async({page,audit})=>{
 const state=await fixture(page,'area',false);await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(page.getByLabel('Saved area revision')).toBeVisible();let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);let downloads=0;page.on('download',()=>downloads++);
 await page.route('**/api/v1/areas/'+id+'/export',async r=>{captured();await held;try{await r.fulfill({headers:{'Cache-Control':'private, no-store','Content-Type':'application/json','ETag':savedArea.etag,'Content-Disposition':`attachment; filename="area-${id}.json"`},body:`{"format":"maps-area-v1","crs":"EPSG:4326","document":${areaDocument}}`});}catch{/* retired account export */}});
 await page.getByRole('button',{name:'Download saved area JSON',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Loaded private area draft')).toHaveText('');release();await page.unroute('**/api/v1/areas/'+id+'/export');await page.getByRole('button',{name:'Check saved area access',exact:true}).click();await expect(page.getByLabel('Saved area revision')).toHaveCount(0);expect(downloads).toBe(0);
});
test('saved area revocation clears the canonical draft and retained selection',async({page,audit})=>{
 const state=await fixture(page,'area');await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(page.getByLabel('Loaded private area draft',{exact:true})).toContainText(canary);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Saved area revision',{exact:true})).toHaveCount(0);await expect(page.getByLabel('Loaded private area draft',{exact:true})).toHaveText('');await expect(page.getByRole('status',{name:'Persistence status'})).toContainText('cleared after access changed');
 expect(await page.evaluate(()=>Object.keys(sessionStorage).filter(k=>k.startsWith('maps.area-ref.')))).toEqual([]);
});
test('saved road revocation closes private selection and cancels its late reload',async({page,audit})=>{
 const state=await fixture(page,'road');await page.getByRole('button',{name:'Open road selector',exact:true}).click();await page.getByLabel('Saved section reference',{exact:true}).fill(id);await page.getByRole('button',{name:'Load saved section',exact:true}).click();await expect(page.getByLabel('Road selection result',{exact:true})).toContainText('Private section '+id);
 state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('status',{name:'Road selection status'})).toContainText('cleared after access changed');await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await page.getByRole('button',{name:'Open road selector',exact:true}).click();await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveValue('');
 state.denied=false;await page.getByLabel('Saved section reference',{exact:true}).fill(id);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/roads/sections/'+id,async request=>{captured();await held;try{await request.fulfill({json:savedRoad});}catch{/* superseded by actor change */}});
 await page.getByRole('button',{name:'Load saved section',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();release();await page.unrouteAll({behavior:'wait'});await expect(page.getByLabel('Road selection result',{exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Open road selector',exact:true})).toBeVisible();
});

test('saved road reload rechecks access and a cancelled restore cannot update the workspace',async({page})=>{
 const state=await fixture(page,'road',true,true);
 const result=page.getByLabel('Road selection result',{exact:true});
 const reference=page.getByLabel('Saved section reference',{exact:true});
 const status=page.getByRole('status',{name:'Road selection status',exact:true});
 const section='**/api/v1/roads/sections/'+id;
 await page.getByRole('button',{name:'Open road selector',exact:true}).click();
 await reference.fill(id);
 await page.getByRole('button',{name:'Load saved section',exact:true}).click();
 await expect(result).toContainText('Private section '+id);
 await page.reload();
 await expect(result).toContainText('Private section '+id);
 await expect.poll(()=>sourceFeatures(page,'road-section-selection')).toBe(1);
 await page.getByRole('button',{name:'Switch fixture map style'}).click();
 await expect.poll(()=>sourceFeatures(page,'road-section-selection')).toBe(1);

 let release!:()=>void,captured!:()=>void,finished!:()=>void;
 const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r),done=new Promise<void>(r=>finished=r);
 const hold=async(route:Route)=>{
  captured();
  await held;
  try{await route.fulfill({json:savedRoad});}catch{/* The browser aborted the old request. */}
  finally{finished();}
 };
 await page.route(section,hold);
 try{
  await page.reload();
  await got;
  const pendingReference=await reference.inputValue();
  await expect(result).toHaveCount(0);
  const cancelled=page.waitForEvent('requestfailed',r=>new URL(r.url()).pathname.endsWith('/roads/sections/'+id));
  await page.getByRole('button',{name:'Cancel road request',exact:true}).click();
  await cancelled;
  release();
  await done;
  // Let the aborted read settle before checking the workspace.
  await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
  await expect(status).toHaveText('Road request cancelled. Draft retained.');
  expect(pendingReference).toBe('');
  await expect(result).toHaveCount(0);
  await expect.poll(()=>sourceFeatures(page,'road-section-selection')).toBe(0);
 }finally{
  release();
  await page.unroute(section,hold);
 }

 state.denied=true;
 await page.reload();
 await expect(status).toContainText('cleared after access changed');
 await expect(reference).toHaveCount(0);
 await expect(result).toHaveCount(0);
 await expect.poll(()=>sourceFeatures(page,'road-section-selection')).toBe(0);
});

async function reverseAt(page:Page,lon='77.603',lat='12.977'){
 const longitude=page.getByLabel('Search longitude',{exact:true});
 if(!await longitude.isVisible())await page.getByText('Reverse lookup and nearby places',{exact:true}).click();
 await longitude.fill(lon);await page.getByLabel('Search latitude',{exact:true}).fill(lat);await page.getByRole('button',{name:'Reverse lookup',exact:true}).click();
}
test('boundary lookup connects coordinate search reverse lookup and actual map clicks without picking one unique address',async({page,audit})=>{
 const state=await fixture(page,'boundaries',true);
 await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('lonlat:77.608,12.97');await page.getByRole('button',{name:'Search places',exact:true}).click();
 const postal=page.getByRole('list',{name:'Postal boundary candidates',exact:true});
 const matches=page.getByRole('list',{name:'Permitted custom areas',exact:true});await expect(matches.getByRole('listitem')).toHaveCount(2);await expect(page.getByLabel('Boundary ambiguity')).toContainText('no unique address');expect(state.lookupPoints.at(-1)).toEqual([77.608,12.97]);
 await expect(postal.getByRole('listitem')).toHaveCount(2);
 await expect(postal).toContainText('012345');
 await expect(postal).toContainText('234567');
 await expect(page.getByRole('status',{name:'Postal boundary lookup status'})).toContainText('No unique address');
 expect(state.postalPoints.at(-1)).toEqual([77.608,12.97]);
 await page.getByRole('button',{name:'Inspect area '+id,exact:true}).click();await expect(page.getByRole('article',{name:'Selected permitted area'})).toContainText(canary);
 await page.getByRole('button',{name:'Clear search',exact:true}).click();await expect(matches).toHaveCount(0);await expect(postal).toHaveCount(0);
 await reverseAt(page);await expect(matches.getByRole('listitem')).toHaveCount(2);expect(state.lookupPoints.at(-1)).toEqual([77.603,12.977]);await expect(postal.getByRole('listitem')).toHaveCount(2);expect(state.postalPoints.at(-1)).toEqual([77.603,12.977]);const repeated=state.lookupPoints.length;await page.getByRole('button',{name:'Reverse lookup',exact:true}).click();await expect.poll(()=>state.lookupPoints.length).toBeGreaterThan(repeated);
 const before=state.lookupPoints.length,postalBefore=state.postalPoints.length;await page.getByRole('button',{name:'Reverse on map',exact:true}).click();const canvas=page.getByLabel('Projection test map',{exact:true}).locator('canvas');await canvas.scrollIntoViewIfNeeded();
 await page.evaluate(()=>{const m=(window as any).__projectionMap;m.getCanvas().addEventListener('click',(e:MouseEvent)=>{const box=m.getCanvas().getBoundingClientRect(),expected=m.unproject([e.clientX-box.left,e.clientY-box.top]);(window as any).__observedProjectionClick=[expected.lng,expected.lat];},{once:true});});
 await canvas.click({position:{x:320,y:240}});
 await expect.poll(()=>state.lookupPoints.length).toBeGreaterThan(before);await expect(matches.getByRole('listitem')).toHaveCount(2);const actual=state.lookupPoints.at(-1)!,expected=await page.evaluate(()=>(window as any).__observedProjectionClick);expect(actual[0]).toBeCloseTo(expected[0],5);expect(actual[1]).toBeCloseTo(expected[1],5);
 await expect.poll(()=>state.postalPoints.length).toBeGreaterThan(postalBefore);
 await expect(postal.getByRole('listitem')).toHaveCount(2);
 expect(state.postalPoints.at(-1)).toEqual(actual);
 expect(page.url()).not.toContain(id);await page.screenshot({path:test.info().outputPath('boundary-map-workflow.png'),fullPage:true});
});
test('paired boundary lookup rejects retired and inconsistent postal responses independently of area access',async({page,audit})=>{
 const state=await fixture(page,'boundaries',false),pattern='**/postal-codes/at-point?**';
 let release!:()=>void,captured!:()=>void,finished!:()=>void;
 const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r),done=new Promise<void>(r=>finished=r);
 await page.route(pattern,async request=>{
  const lon=new URL(request.request().url()).searchParams.get('lon');
  if(lon==='77.603'){
   captured();await held;
   try{await request.fulfill({json:postalPoint(['111111'])});}catch{/* Expected when the replaced request aborts. */}finally{finished();}
  }else if(lon==='77.604')await request.fulfill({json:postalPoint(['222222'],false)});
  else await request.fulfill({json:postalPoint(['333333','333333'])});
 });
 await reverseAt(page);await got;
 await reverseAt(page,'77.604','12.977');
 const postal=page.getByRole('list',{name:'Postal boundary candidates'}),status=page.getByRole('status',{name:'Postal boundary lookup status'}),areas=page.getByRole('list',{name:'Permitted custom areas'});
 await expect(postal).toContainText('222222');await expect(status).toContainText('incomplete');
 release();await done;await expect(postal).not.toContainText('111111');
 await reverseAt(page,'77.605','12.977');await expect(status).toContainText('unavailable');await expect(postal).toHaveCount(0);await expect(areas.getByRole('listitem')).toHaveCount(2);
 await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect(areas).toHaveCount(0);
 const before=state.lookupPoints.length;
 await reverseAt(page,'77.604','12.977');await expect(postal).toContainText('222222');
 await expect(areas).toHaveCount(0);expect(state.lookupPoints).toHaveLength(before);
});

test('boundary lookup pages every permitted result and rejects duplicate malformed summaries',async({page,audit})=>{
 const state=await fixture(page,'boundaries');state.paged=true;await reverseAt(page);const matches=page.getByRole('list',{name:'Permitted custom areas'});await expect(matches.getByRole('listitem')).toHaveCount(20);await expect(page.getByText('This page is not the complete boundary answer.',{exact:false})).toBeVisible();await page.getByRole('button',{name:'Next boundary matches',exact:true}).click();await expect(matches.getByRole('listitem')).toHaveCount(1);await expect(matches).toContainText('000000000730');
 state.empty=true;await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(page.getByRole('status',{name:'Boundary lookup status',exact:true})).toContainText('does not establish a unique address');
 state.empty=false;state.malformed=true;await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(matches).toHaveCount(0);await expect(page.getByRole('status',{name:'Boundary lookup status',exact:true})).toContainText('access changed');state.malformed=false;state.cacheable=true;await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(matches).toHaveCount(0);
});
test('boundary lookup cancellation actor changes and revocation cannot restore late private matches',async({page,audit})=>{
 const state=await fixture(page,'boundaries');let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/areas/at-point?**',async request=>{captured();await held;try{await request.fulfill({headers:{'Cache-Control':'private, no-store'},json:{items:[{id,revision:1}]}});}catch{/* cancelled private read */}});
 await reverseAt(page);await got;await page.getByRole('button',{name:'Cancel boundary lookup',exact:true}).click();release();await page.unroute('**/api/v1/areas/at-point?**');await expect(page.getByRole('list',{name:'Permitted custom areas'})).toHaveCount(0);
 await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'}).getByRole('listitem')).toHaveCount(2);state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'})).toHaveCount(0);
 await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'}).getByRole('listitem')).toHaveCount(1);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'})).toHaveCount(0);await expect(page.getByLabel('Public fixture')).toBeVisible();
});
async function coloredPixels(page:Page,rgb:number[],path?:string){
 const image=PNG.sync.read(await page.getByLabel('Projection test map',{exact:true}).screenshot({animations:'disabled',...(path?{path}:{})}));let count=0;
 for(let i=0;i<image.data.length;i+=4)if(rgb.every((v,j)=>Math.abs(image.data[i+j]-v)<4))count++;
 return count;
}
async function sourceFeatures(page:Page,source:string){return page.evaluate(key=>{const s=(window as any).__projectionMap.getSource(key);const data=s?.serialize().data;return data&&typeof data==='object'?(data.type==='Feature'?1:data.features.length):0;},source);}
for(const target of [{kind:'route',source:'saved-route-selection',color:[161,63,130]},{kind:'area',source:'saved-area',color:[191,219,217]},{kind:'road',source:'road-section-selection',color:[192,77,22]}]){
 test('real map '+target.kind+' overlay reconstructs once across styles and disappears after revoked access',async({page,audit})=>{
  const state=await fixture(page,target.kind,true);
  if(target.kind==='route')await route(page);
  else if(target.kind==='area'){await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(page.getByLabel('Saved area revision')).toBeVisible();}
  else{await page.getByRole('button',{name:'Open road selector',exact:true}).click();await page.getByLabel('Saved section reference',{exact:true}).fill(id);await page.getByRole('button',{name:'Load saved section',exact:true}).click();await expect(page.getByLabel('Road selection result')).toBeVisible();}
  await expect.poll(()=>sourceFeatures(page,target.source)).toBeGreaterThan(0);await expect.poll(()=>coloredPixels(page,target.color)).toBeGreaterThan(20);await page.getByLabel('Projection test map',{exact:true}).screenshot({path:test.info().outputPath('overlay-visible.png')});
  for(let i=0;i<2;i++){await page.getByRole('button',{name:'Switch fixture map style',exact:true}).click();await expect.poll(()=>sourceFeatures(page,target.source)).toBeGreaterThan(0);await expect.poll(()=>coloredPixels(page,target.color)).toBeGreaterThan(20);}
  const sources=await page.evaluate(key=>Object.keys((window as any).__projectionMap.getStyle().sources).filter(k=>k===key).length,target.source);expect(sources).toBe(1);
  state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect.poll(()=>sourceFeatures(page,target.source)).toBe(0);await expect.poll(()=>coloredPixels(page,target.color)).toBe(0);
  await page.getByRole('button',{name:'Switch fixture map style',exact:true}).click();await expect.poll(()=>sourceFeatures(page,target.source)).toBe(0);await expect.poll(()=>coloredPixels(page,target.color)).toBe(0);await page.getByLabel('Projection test map',{exact:true}).screenshot({path:test.info().outputPath('revoked-overlay-cleared.png')});
 });
}

async function myAreas(page:Page){await page.getByRole('checkbox',{name:'My areas',exact:false}).check();await expect(page.getByRole('list',{name:'Private areas',exact:true})).toContainText(canary);await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(1);}
async function moveOverlayMap(page:Page){const canvas=page.locator('.maplibregl-canvas');await canvas.focus();await canvas.press('ArrowRight');}
test('private overlay access check awaits a queued viewport refresh and revocation clears real pixels',async({page,audit})=>{
 const state=await fixture(page,'overlay');await myAreas(page);await expect.poll(()=>coloredPixels(page,[245,206,225])).toBeGreaterThan(20);
 let releaseOld!:()=>void,captureOld!:()=>void,releaseFresh!:()=>void,captureFresh!:()=>void;
 const oldHeld=new Promise<void>(r=>releaseOld=r),oldStarted=new Promise<void>(r=>captureOld=r);
 const freshHeld=new Promise<void>(r=>releaseFresh=r),freshStarted=new Promise<void>(r=>captureFresh=r);
 let calls=0;
 await page.route('**/api/v1/areas/overlay/**',async request=>{
  calls++;
  if(calls===1){
   captureOld();await oldHeld;
   await request.fulfill({headers:{'Cache-Control':'private, no-store','Content-Type':'application/geo+json'},body:JSON.stringify(overlayCollection(id,2))});
  }else{
   captureFresh();await freshHeld;
   await request.fulfill({status:404,json:{code:'RESOURCE_UNAVAILABLE'}});
  }
 });
 try{
  await moveOverlayMap(page);await oldStarted;await page.getByRole('button',{name:'Check fixture access'}).click();
  const checks=page.getByLabel('Completed fixture access checks');
  const finishedBeforeProjection=await expect(checks).toHaveText('1',{timeout:250}).then(()=>true,()=>false);expect(finishedBeforeProjection).toBe(false);
  releaseOld();await freshStarted;
  await expect(page.getByRole('list',{name:'Private areas',exact:true})).toContainText('revision 1');
  releaseFresh();await expect(checks).toHaveText('1');
  await expect(page.getByRole('list',{name:'Private areas',exact:true}).getByRole('listitem')).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(0);await expect.poll(()=>coloredPixels(page,[245,206,225])).toBe(0);expect(calls).toBe(2);
 }finally{releaseOld();releaseFresh();await page.unroute('**/api/v1/areas/overlay/**');}
 state.denied=true;await page.getByRole('button',{name:'Switch fixture map style'}).click();await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(0);
});
test('private overlay account changes do not share pending refresh state or restore a late old actor',async({page,audit})=>{
 const state=await fixture(page,'overlay');await myAreas(page);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);let first=true;
 await page.route('**/api/v1/areas/overlay/**',async request=>{if(first){first=false;captured();await held;try{await request.fulfill({headers:{'Cache-Control':'private, no-store','Content-Type':'application/geo+json'},body:JSON.stringify(overlayCollection())});}catch{/* cancelled former actor */}}else await request.fallback();});
 await moveOverlayMap(page);await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('list',{name:'Private areas',exact:true}).getByRole('listitem')).toHaveCount(0);release();await page.unroute('**/api/v1/areas/overlay/**');await expect(page.getByLabel('Completed fixture access checks')).toHaveText('1');await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(0);
 state.actor=id;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('list',{name:'Private areas',exact:true})).toContainText(canary);await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(1);await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(0);await expect.poll(()=>coloredPixels(page,[245,206,225])).toBe(0);
});
test('private overlay committed revisions and selection reconstruct once through a pending style change',async({page,audit})=>{
 const state=await fixture(page,'overlay');await myAreas(page);const selection=page.getByRole('list',{name:'Private areas',exact:true}).getByRole('button');await selection.click();await expect(selection).toHaveAttribute('aria-pressed','true');state.overlayRevision=2;
 let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);let first=true;
 await page.route('**/api/v1/areas/overlay/**',async request=>{if(first){first=false;captured();await held;try{await request.fulfill({headers:{'Cache-Control':'private, no-store','Content-Type':'application/geo+json'},body:JSON.stringify(overlayCollection(id,2))});}catch{/* cancelled refresh */}}else await request.fallback();});
 await page.getByRole('button',{name:'Check fixture access'}).click();await got;await page.getByRole('button',{name:'Switch fixture map style'}).click();release();await page.unroute('**/api/v1/areas/overlay/**');await expect(selection).toContainText('revision 2');await expect(selection).toHaveAttribute('aria-pressed','true');await expect.poll(()=>coloredPixels(page,[245,206,225])).toBeGreaterThan(20);
 await page.getByRole('button',{name:'Switch fixture map style'}).click();await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(1);const layers=await page.evaluate(()=>(window as any).__projectionMap.getStyle().layers.filter((x:any)=>x.source==='authorized-private-areas').map((x:any)=>x.id));expect(layers.sort()).toEqual(['authorized-private-areas-fill','authorized-private-areas-line']);await expect.poll(()=>coloredPixels(page,[245,206,225],test.info().outputPath('verified-private-overlay-map.png'))).toBeGreaterThan(20);await page.screenshot({path:test.info().outputPath('private-overlay-revision-style.png'),fullPage:true});
});

test('private overlay access deadline clears a held response and explicit refresh recovers',async({page,audit})=>{
 await fixture(page,'overlay');await myAreas(page);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/areas/overlay/**',async request=>{captured();await held;try{await request.fulfill({headers:{'Cache-Control':'private, no-store','Content-Type':'application/geo+json'},body:JSON.stringify(overlayCollection())});}catch{/* deadline cancelled private transport */}});
 await page.getByRole('button',{name:'Check fixture access'}).click();await got;await expect(page.getByLabel('Completed fixture access checks')).toHaveText('1',{timeout:4500});await expect(page.getByRole('list',{name:'Private areas',exact:true}).getByRole('listitem')).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(0);await expect.poll(()=>coloredPixels(page,[245,206,225])).toBe(0);
 release();await page.unroute('**/api/v1/areas/overlay/**');await page.getByRole('button',{name:'Refresh private areas',exact:true}).click();await expect(page.getByRole('list',{name:'Private areas',exact:true})).toContainText(canary);await expect.poll(()=>sourceFeatures(page,'authorized-private-areas')).toBe(1);await expect(page.getByLabel('Public fixture')).toBeVisible();
});

async function loadedArea(page:Page){await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();await page.getByLabel('Saved area',{exact:true}).selectOption(id);await page.getByRole('button',{name:'Load selected area',exact:true}).click();await expect(page.getByLabel('Loaded private area draft',{exact:true})).toContainText(canary);}
test('saved area direct denied read clears the loaded draft and its real map projection',async({page,audit})=>{
 await fixture(page,'area');await loadedArea(page);await expect.poll(()=>coloredPixels(page,[191,219,217])).toBeGreaterThan(20);
 await page.route('**/api/v1/areas/'+id,async request=>{await request.fulfill({status:403,json:{code:'DENIED'}});});await page.getByRole('button',{name:'Compare latest area',exact:true}).click();await expect(page.getByLabel('Loaded private area draft',{exact:true})).toHaveText('');await expect(page.getByLabel('Saved area revision',{exact:true})).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'saved-area')).toBe(0);await expect.poll(()=>coloredPixels(page,[191,219,217])).toBe(0);await expect(page.getByRole('button',{name:'Check saved area access'})).toBeVisible();
});

test('saved area failed direct checks hide old fields for unauthenticated missing and malformed responses',async({page,audit})=>{
 for(const fault of ['401','404','500','malformed','mismatched']){
  await fixture(page,'area',false);await loadedArea(page);await page.route('**/api/v1/areas/'+id,async request=>{await request.fulfill(fault==='malformed'?{json:{id,revision:1}}:fault==='mismatched'?{json:{...savedArea,id:other,etag:`"area:${other}:1"`}}:{status:Number(fault),json:{code:'AREA_UNAVAILABLE'}});});await page.getByRole('button',{name:'Compare latest area',exact:true}).click();await expect(page.getByLabel('Loaded private area draft',{exact:true})).toHaveText('');await expect(page.getByRole('button',{name:'Check saved area access'})).toBeVisible();await expect(page.getByLabel('Saved area revision',{exact:true})).toHaveCount(0);await page.unroute('**/api/v1/areas/'+id);
 }
});
test('saved area denied uncertain mutation stays hidden and retries the exact command only after current access',async({page,audit})=>{
 await fixture(page,'area');await loadedArea(page);let allowed=false;const commands:{key:string;body:string;method:string;etag:string}[]=[];
 await page.route('**/api/v1/areas/'+id,async request=>{
  if(request.request().method()==='PUT'){
   commands.push({key:request.request().headers()['idempotency-key'],body:request.request().postData()!,method:request.request().method(),etag:request.request().headers()['if-match']});
   await request.fulfill(allowed?{json:{...savedArea,revision:2,etag:`"area:${id}:2"`,committed_revision:2,operation_key:commands.at(-1)!.key}}:{status:403,json:{code:'DENIED'}});return;
  }
  if(!allowed){await request.fulfill({status:403,json:{code:'DENIED'}});return;}await request.fallback();
 });
 await page.getByRole('button',{name:'Save area',exact:true}).click();await expect(page.getByRole('button',{name:'Check saved area access'})).toBeVisible();await expect(page.getByLabel('Loaded private area draft',{exact:true})).toHaveText('');await expect(page.getByRole('button',{name:'Retry same save',exact:true})).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'saved-area')).toBe(0);await expect.poll(()=>coloredPixels(page,[191,219,217])).toBe(0);
 await page.getByRole('button',{name:'Check saved area access'}).click();await expect(page.getByRole('button',{name:'Check saved area access'})).toBeEnabled();await expect(page.getByRole('button',{name:'Retry same save',exact:true})).toHaveCount(0);expect(commands).toHaveLength(1);
 allowed=true;await page.getByRole('button',{name:'Check saved area access'}).click();await expect(page.getByRole('button',{name:'Retry same save',exact:true})).toBeVisible();await expect(page.getByLabel('Loaded private area draft',{exact:true})).toHaveText('');await page.getByRole('button',{name:'Retry same save',exact:true}).click();await expect(page.getByRole('status',{name:'Persistence status'})).toContainText('Saved revision 2');expect(commands).toHaveLength(2);expect(commands[1]).toEqual(commands[0]);await expect(page.getByLabel('Loaded private area draft',{exact:true})).toContainText(canary);await expect.poll(()=>coloredPixels(page,[191,219,217])).toBeGreaterThan(20);await page.screenshot({path:test.info().outputPath('saved-area-recovered.png'),fullPage:true});
});
test('saved area account changes after offline quarantine discard the previous mutation',async({page,audit})=>{
 const state=await fixture(page,'area',false);await loadedArea(page);let calls=0;await page.route('**/api/v1/areas/'+id,async request=>{if(request.request().method()==='PUT'){calls++;await request.fulfill({status:401,json:{code:'AUTHENTICATION_REQUIRED'}});return;}await request.fallback();});await page.getByRole('button',{name:'Save area',exact:true}).click();await expect(page.getByRole('button',{name:'Check saved area access'})).toBeVisible();await page.context().setOffline(true);state.actor=other;await page.context().setOffline(false);await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Completed fixture access checks')).toHaveText('1');await page.getByRole('button',{name:'Check saved area access'}).click();await expect(page.getByRole('button',{name:'Refresh saved areas',exact:true})).toBeVisible();await expect(page.getByRole('button',{name:'Retry same save',exact:true})).toHaveCount(0);await expect(page.getByLabel('Loaded private area draft',{exact:true})).toHaveText('');expect(calls).toBe(1);
});

for(const projection of ['editor','road'])test(`metadata mutation ${projection} denial hides drafts before consuming an oversized refusal body`,async({page,audit})=>{
 await fixture(page,projection,false);if(projection==='road'){await page.getByRole('button',{name:'Open road selector',exact:true}).click();await page.getByLabel('Saved section reference',{exact:true}).fill(id);await page.getByRole('button',{name:'Load saved section',exact:true}).click();await expect(page.getByLabel('Road selection result',{exact:true})).toContainText('Private section '+id);}
 const editor=page.getByRole('region',{name:'Metadata editor',exact:true});await editor.getByRole('button',{name:'New metadata record',exact:true}).click();const fields=editor.getByLabel('Metadata attributes JSON',{exact:true});await fields.fill(draft);const namespace=projection==='road'?'road-metadata':'metadata';let calls=0;await page.route('**/api/v1/'+namespace+'/records',async r=>{calls++;await r.fulfill({status:403,contentType:'text/plain',body:'PRIVATE_SERVER_CANARY'.repeat(20000)});});
 await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0,{timeout:500});expect(calls).toBe(1);await expect(page.getByRole('button',{name:'Retry same metadata operation',exact:true})).toHaveCount(0);await expect(page.getByLabel('Public fixture')).toBeVisible();if(projection==='road')await expect(page.getByLabel('Saved section reference',{exact:true})).toHaveCount(0);
});

test('quarantined new route save can be discarded and replaced without replaying the old command',async({page,audit})=>{
 await fixture(page,'save',false);await page.getByLabel('New saved route name',{exact:true}).fill(canary);const commands:{key:string;body:string}[]=[];await page.route('**/api/v1/saved-routes',async r=>{commands.push({key:r.request().headers()['idempotency-key'],body:r.request().postData()!});if(commands.length===1)await r.fulfill({status:403,json:{code:'DENIED'}});else await r.fallback();});await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByLabel('New saved route name',{exact:true})).toHaveCount(0);await page.getByRole('button',{name:'Discard uncertain route save',exact:true}).click();await expect(page.getByRole('status',{name:'Selected route save status'})).toContainText('server outcome remains unknown');await expect(page.getByLabel('Saved route callback count')).toHaveText('0');await page.getByRole('button',{name:'Check route save access',exact:true}).click();await expect(page.getByLabel('New saved route name',{exact:true})).toHaveValue('');await expect(page.getByRole('button',{name:'Retry selected route save',exact:true})).toHaveCount(0);expect(commands).toHaveLength(1);await page.getByLabel('New saved route name',{exact:true}).fill('Fresh explicit route');await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByLabel('Saved route callback count')).toHaveText('1');expect(commands).toHaveLength(2);expect(commands[1].key).not.toBe(commands[0].key);expect(commands[1].body).not.toContain(canary);expect(commands[1].body).toContain('Fresh explicit route');
});

for(const kind of ['area','route','editor'])test(`quarantined ${kind} command can be explicitly discarded after permanent denial without replay`,async({page,audit})=>{
 const state=await fixture(page,kind,false);if(kind==='area')await loadedArea(page);else if(kind==='route')await route(page);else{await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);}
 if(kind==='route')await page.getByLabel('Saved route name',{exact:true}).fill('Uncertain private rename');
 const path=kind==='area'?'areas/'+id:kind==='route'?'saved-routes/'+id+'/name':'metadata/records';let writes=0;
 await page.route('**/api/v1/'+path,async r=>{if(r.request().method()==='GET'){await r.fallback();return;}writes++;await r.fulfill({status:403,json:{code:'DENIED'}});});
 const save=kind==='area'?'Save area':kind==='route'?'Save route name':'Save metadata',check=kind==='area'?'Check saved area access':kind==='route'?'Check saved route access':'Check metadata access',discard=kind==='area'?'Discard uncertain area save':kind==='route'?'Discard uncertain route edit':'Discard retained metadata draft';
 await page.getByRole('button',{name:save,exact:true}).click();await expect(page.getByRole('button',{name:discard,exact:true})).toBeVisible();state.denied=true;const logged=page.waitForEvent('console',{predicate:m=>kind==='area'?m.text().includes('"operation":"saved_area"')&&m.text().includes('"error_kind":"access_unavailable"'):m.text().includes('"stage":"reopen"')});await page.getByRole('button',{name:check,exact:true}).click();await logged;await expect(page.getByRole('button',{name:discard,exact:true})).toBeEnabled();
 await page.getByRole('button',{name:discard,exact:true}).click();await expect(page.getByRole('button',{name:discard,exact:true})).toHaveCount(0);await expect(page.getByRole('status',{name:kind==='area'?'Persistence status':kind==='route'?'Saved route status':'Metadata status',exact:true})).toContainText('server outcome remains unknown');await page.getByRole('button',{name:check,exact:true}).click();
 if(kind==='area'){await expect(page.getByRole('button',{name:'Refresh saved areas',exact:true})).toBeVisible();await expect(page.getByLabel('Loaded private area draft')).toHaveText('');await expect(page.getByRole('button',{name:'Retry same save',exact:true})).toHaveCount(0);}else if(kind==='route'){await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveValue('');await expect(page.getByLabel('Saved route identity',{exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Retry saved route edit',exact:true})).toHaveCount(0);}else{await expect(page.getByRole('button',{name:'New metadata record',exact:true})).toBeEnabled();await page.getByRole('button',{name:'New metadata record',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue('{}');await expect(page.getByRole('button',{name:'Retry same metadata operation',exact:true})).toHaveCount(0);}
 expect(writes).toBe(1);await expect(page.getByLabel('Public fixture')).toBeVisible();
});

test('metadata direct denied read hides exact draft fields until the same resource is checked',async({page,audit})=>{
 const state=await fixture(page,'editor',false);await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);state.denied=true;await page.getByRole('button',{name:'Refresh metadata records',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0,{timeout:500});const refused=page.waitForEvent('console',{predicate:m=>m.text().includes('"stage":"reopen"')});await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await refused;await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);state.denied=false;await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue(draft);
});

test('metadata offline account change discards hidden draft before reopening',async({page,audit})=>{
 const state=await fixture(page,'editor',false);await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);await page.context().setOffline(true);await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);state.actor=other;await page.context().setOffline(false);await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Completed fixture access checks')).toHaveText('1');await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await page.getByRole('button',{name:'New metadata record',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue('{}');
});

test('saved route denied edit hides private identity annotations and real path immediately',async({page,audit})=>{
 await fixture(page,'route');await route(page);await page.getByLabel('Saved route name',{exact:true}).fill('Private edit');await page.route('**/api/v1/saved-routes/'+id+'/name',request=>request.fulfill({status:403,contentType:'text/plain',body:'PRIVATE_SERVER_CANARY'.repeat(2048)}));await page.getByRole('button',{name:'Save route name',exact:true}).click();await expect(page.getByLabel('Saved route identity',{exact:true})).toHaveCount(0,{timeout:500});await expect(page.getByRole('list',{name:'Saved path annotations'})).toHaveCount(0);await expect.poll(()=>sourceFeatures(page,'saved-route-selection')).toBe(0);await expect.poll(()=>coloredPixels(page,[161,63,130])).toBe(0);await expect(page.getByRole('button',{name:'Check saved route access'})).toBeVisible();
});

test('saved route denied edit retains its exact command through current revision change and verified recovery',async({page,audit})=>{
 await fixture(page,'route');await route(page);await page.getByLabel('Saved route name',{exact:true}).fill('Recovered route name');const commands:{key:string;body:string;etag:string}[]=[];let allowed=false;
 await page.route('**/api/v1/saved-routes/'+id,async request=>{if(!allowed){await request.fulfill({status:404,json:{error:{code:'NOT_FOUND'}}});return;}await request.fulfill({json:{...saved,revision:2,name:'Recovered route name'}});});
 await page.route('**/api/v1/saved-routes/'+id+'/name',async request=>{commands.push({key:request.request().headers()['idempotency-key'],body:request.request().postData()!,etag:request.request().headers()['if-match']});await request.fulfill(allowed?{json:{resource_id:id,event_id:other,revision:2}}:{status:404,json:{error:{code:'NOT_FOUND'}}});});
 await page.getByRole('button',{name:'Save route name',exact:true}).click();await expect(page.getByRole('button',{name:'Check saved route access'})).toBeVisible();await expect(page.getByLabel('Saved route identity')).toHaveCount(0);
 const refused=page.waitForEvent('console',{predicate:m=>m.text().includes('"operation":"saved_route"')&&m.text().includes('"stage":"reopen"')});await page.getByRole('button',{name:'Check saved route access'}).click();await refused;await expect(page.getByRole('button',{name:'Retry saved route edit'})).toHaveCount(0);expect(commands).toHaveLength(1);
 allowed=true;await page.getByRole('button',{name:'Check saved route access'}).click();await expect(page.getByRole('button',{name:'Retry saved route edit'})).toBeVisible();await expect(page.getByLabel('Saved route identity')).toHaveCount(0);await page.getByRole('button',{name:'Retry saved route edit'}).click();await expect(page.getByLabel('Saved route identity')).toContainText('Recovered route name');expect(commands).toHaveLength(2);expect(commands[1]).toEqual(commands[0]);expect(commands[1].etag).toBe(`"saved-route:${id}:1"`);await expect.poll(()=>coloredPixels(page,[161,63,130])).toBeGreaterThan(20);await page.screenshot({path:test.info().outputPath('saved-route-edit-recovered.png'),fullPage:true});
});
test('saved route uncertain edit is discarded on offline account change and late old acknowledgements are fenced',async({page,audit})=>{
 for(const mode of ['denied','held']){
  const state=await fixture(page,'route',false);await route(page);await page.getByLabel('Saved route name',{exact:true}).fill('Old account edit');let calls=0;let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
  await page.route('**/api/v1/saved-routes/'+id+'/name',async request=>{calls++;captured();if(mode==='held')await held;try{await request.fulfill(mode==='held'?{json:{resource_id:id,event_id:other,revision:2}}:{status:401,json:{error:{code:'AUTHENTICATION_REQUIRED'}}});}catch{/* cancelled former account */}});
  await page.getByRole('button',{name:'Save route name',exact:true}).click();await got;if(mode==='denied'){await expect(page.getByRole('button',{name:'Check saved route access'})).toBeVisible();await page.context().setOffline(true);}state.actor=other;if(mode==='denied')await page.context().setOffline(false);await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Completed fixture access checks')).toHaveText('1');await expect(page.getByLabel('Saved route identity')).toHaveCount(0);release();await page.unroute('**/api/v1/saved-routes/'+id+'/name');await page.getByRole('button',{name:'Check saved route access'}).click();await expect(page.getByRole('button',{name:'Load saved route'})).toBeVisible();await expect(page.getByRole('button',{name:'Retry saved route edit'})).toHaveCount(0);await expect(page.getByLabel('Saved route name',{exact:true})).toHaveCount(0);expect(calls).toBe(1);
 }
});
test('route save direct creation denials hide its name and preserve the same account command for explicit retry',async({page,audit})=>{
 for(const status of [401,403,404]){
  await fixture(page,'save',false);const commands:{key:string;body:string}[]=[];let allowed=false;await page.route('**/api/v1/saved-routes',async request=>{commands.push({key:request.request().headers()['idempotency-key'],body:request.request().postData()!});await request.fulfill(allowed?{json:{resource_id:id,event_id:other,revision:1}}:{status,json:{error:{code:'ACCESS_UNAVAILABLE'}}});});await page.getByLabel('New saved route name',{exact:true}).fill(canary);await page.getByRole('button',{name:'Save selected route',exact:true}).click();await expect(page.getByLabel('New saved route name',{exact:true})).toHaveCount(0,{timeout:500});await expect(page.getByLabel('Saved route callback count')).toHaveText('0');allowed=true;await page.getByRole('button',{name:'Check route save access'}).click();await expect(page.getByRole('button',{name:'Retry selected route save',exact:true})).toBeVisible();await page.getByRole('button',{name:'Retry selected route save',exact:true}).click();await expect(page.getByLabel('Saved route callback count')).toHaveText('1');await expect(page.getByLabel('Saved route identity')).toContainText(id);expect(commands).toHaveLength(2);expect(commands[1]).toEqual(commands[0]);await page.unroute('**/api/v1/saved-routes');
 }
});
