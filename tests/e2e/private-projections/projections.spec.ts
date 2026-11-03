import {test as base,expect,type Page} from '@playwright/test';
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
const areaDocument=JSON.stringify({name:canary,attributes:{note:canary},geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}});
const savedArea={id,revision:1,lifecycle:'active',etag:`"area:${id}:1"`,document_json:areaDocument,document_sha256:createHash('sha256').update(areaDocument).digest('hex'),metadata_json:JSON.stringify({attributes:{note:canary}}),summary:{shape_sha256:'sha256:'+'a'.repeat(64),coverage_snapshot:'sha256:'+'b'.repeat(64),area_m2:10,perimeter_m:20,parts:1,holes:0,vertices:4}};
const edge={edge_id:'18446744073709551615',segment_id:'segment-a',road_id:other,forward:true,carriageway:'north',level:0,node_ids:['a','b'],geometry:[[77.6,12.974],[77.606,12.98]]};
const roadDocument=JSON.stringify({schema_version:1,graph_release:'graph',profile_release:'profile',catalog_sha256:'a'.repeat(64),state:'matched',selection:{road_id:other,scope:'interval',direction:'selected',method:'selected_edges',confidence_permille:1000,spans:[{edge_id:edge.edge_id,from_ppm:0,to_ppm:1000000}],anchors:edge.geometry},bindings:[{edge_id:edge.edge_id,from_ppm:0,to_ppm:1000000,edge}]});
const savedRoad={id,revision:1,etag:`"road:${id}:1"`,document_json:roadDocument,document_sha256:createHash('sha256').update(roadDocument).digest('hex')};
const test=base.extend<{audit:void}>({audit:[async({page},use,info)=>{
 const errors:string[]=[],diagnostics:string[]=[],requests:{path:string;method:string}[]=[];
 page.on('pageerror',()=>errors.push('pageerror'));
 page.on('console',message=>{if(message.type()==='info')diagnostics.push(message.text());});
 page.on('request',request=>{const u=new URL(request.url());if(u.pathname.includes('/api/'))requests.push({path:u.pathname,method:request.method()});});
 await use();await info.attach('projection-diagnostics',{body:JSON.stringify({errors,diagnostics,requests},null,2),contentType:'application/json'});
 expect(errors).toEqual([]);expect(diagnostics.join('\n')).not.toContain(canary);expect(diagnostics.join('\n')).not.toContain('PRIVATE_DRAFT_CANARY');
 },{auto:true}]});
const replay=JSON.parse(await readFile(new URL('../../fixtures/workflows/replay.json',import.meta.url),'utf8')).responses;
async function fixture(page:Page,projection='inspection',realMap=true){
 const state={actor:id,authenticated:true,available:true,denied:false,withdrawn:false,malformed:false,paged:false,empty:false,cacheable:false,lookupPoints:[] as number[][],saveFailure:false,mutations:[] as {actor:string;key:string;body:string}[]};
 await page.route('**/api/v1/**',async route=>{
  const path=new URL(route.request().url()).pathname;
  if(path.endsWith('/auth/session')){await route.fulfill({json:{available:state.available,authenticated:state.authenticated,mfa:true,...(state.authenticated?{subject:state.actor,csrf:'owned-mock-csrf',expires_at:'2099-01-01T00:00:00Z'}:{})}});return;}
  if(path.endsWith('/auth/logout')){state.authenticated=false;await route.fulfill({status:204});return;}
  if(path.endsWith('/api/v1/saved-routes')&&route.request().method()==='POST'){state.mutations.push({actor:state.actor,key:route.request().headers()['idempotency-key'],body:route.request().postData()!});if(state.saveFailure){await route.abort('connectionreset');return;}await route.fulfill({json:{resource_id:id,event_id:other,revision:1}});return;}
  if(path.endsWith('/api/v1/search')){await route.fulfill({json:replay['/api/v1/search?q=lonlat%3A77.608%2C12.97'].body});return;}
  if(path.endsWith('/api/v1/reverse')){const value=structuredClone(replay['/api/v1/features/osm:node:9102'].body);value.features=[];await route.fulfill({json:value});return;}
  if(path.endsWith('/api/v1/areas/at-point')){
   const q=new URL(route.request().url()).searchParams;state.lookupPoints.push([Number(q.get('lon')),Number(q.get('lat'))]);
   const ref=(n:number)=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
   const items=state.empty?[]:state.paged?(q.has('after')?[{id:ref(730),revision:1}]:Array.from({length:20},(_,i)=>({id:ref(710+i),revision:1}))):state.actor===other?[{id:other,revision:1}]:[{id,revision:1},{id:other,revision:1}];
   await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{headers:{'Cache-Control':state.cacheable?'public, max-age=60':'private, no-store'},json:state.malformed?{items:[{id,revision:1},{id,revision:1}]}:{items,...(state.paged&&!q.has('after')&&!state.empty?{next_after:ref(729)}:{})}});return;
  }
  if(path.includes('/inspection/')){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:{target:'areas/'+id+'/1',effective_at:'2026-11-03T00:00:00Z',truncated:false,items:state.withdrawn?[]:[{id,revision:1,document_json:JSON.stringify({subject_kind:'custom_area',subject_id:id,subject_revision:'1',attributes:{note:canary}}),matches:[]}]}});return;}
  if(path.endsWith('/saved-routes/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:saved});return;}
  if(path.endsWith('/roads/sections/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:savedRoad});return;}
  if(path.endsWith('/api/v1/areas/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:savedArea});return;}
  if(path.endsWith('/api/v1/areas')){await route.fulfill({json:{items:[{id,revision:1}]}});return;}
  if(path.endsWith('/metadata/areas/'+id)){await route.fulfill(state.denied?{status:404,json:{code:'RESOURCE_UNAVAILABLE'}}:{json:state.malformed?{}:{items:[]}});return;}
  await route.fulfill({status:404,json:{code:'RESOURCE_UNAVAILABLE'}});
 });
 await page.goto(url+'?projection='+projection+(realMap?'&map=1':''));await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();if(realMap)await expect(page.getByRole('status',{name:'Projection map status'})).toHaveText('Map ready.',{timeout:20000});return state;
}
async function inspect(page:Page){await page.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(page.getByRole('article',{name:'Inspected metadata '+id,exact:true})).toContainText(canary);}
async function route(page:Page){await page.getByLabel('Saved route reference',{exact:true}).fill(id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText(canary);}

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
 const state=await fixture(page,'route');await route(page);await expect(page.getByRole('list',{name:'Saved path annotations'})).toContainText(canary);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Saved route identity',{exact:true})).toHaveCount(0);await expect(page.getByRole('list',{name:'Saved path annotations'})).toHaveCount(0);await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveValue('');await expect(page.getByRole('status',{name:'Saved route status'})).toContainText('cleared after access changed');
 expect(await page.evaluate(()=>Object.keys(sessionStorage).filter(k=>k.startsWith('maps.route-ref.')))).toEqual([]);
});
test('saved route actor switch clears the selection and fences a pending load',async({page,audit})=>{
 const state=await fixture(page,'route');await route(page);let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/saved-routes/'+id,async request=>{captured();await held;try{await request.fulfill({json:saved});}catch{/* superseded by the real component's abort */}});
 await page.getByRole('button',{name:'Load saved route',exact:true}).click();await got;state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Saved route reference',{exact:true})).toHaveValue('');release();await page.unrouteAll({behavior:'wait'});await expect(page.getByLabel('Saved route identity',{exact:true})).toHaveCount(0);
});
test('metadata draft stays hidden during access failure and resumes exact bytes only after a same-actor resource check',async({page,audit})=>{
 const state=await fixture(page,'editor');await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);
 const refused=async()=>{const logged=page.waitForEvent('console',{predicate:message=>message.text().includes('"stage":"reopen"')});await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await logged;await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);};
 await refused();state.denied=false;state.malformed=true;await refused();state.malformed=false;await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue(draft);
});
test('metadata actor switch drops the previous account private draft fields',async({page,audit})=>{
 const state=await fixture(page,'editor');await page.getByRole('button',{name:'New metadata record',exact:true}).click();await page.getByLabel('Metadata attributes JSON',{exact:true}).fill(draft);state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveCount(0);await page.getByRole('button',{name:'Check metadata access',exact:true}).click();await page.getByRole('button',{name:'New metadata record',exact:true}).click();await expect(page.getByLabel('Metadata attributes JSON',{exact:true})).toHaveValue('{}');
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

async function reverseAt(page:Page,lon='77.603',lat='12.977'){
 await page.getByText('Reverse lookup and nearby places',{exact:true}).click();
 await page.getByLabel('Search longitude',{exact:true}).fill(lon);await page.getByLabel('Search latitude',{exact:true}).fill(lat);await page.getByRole('button',{name:'Reverse lookup',exact:true}).click();
}
test('boundary lookup connects coordinate search reverse lookup and actual map clicks without picking one unique address',async({page,audit})=>{
 const state=await fixture(page,'boundaries',true);
 await page.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('lonlat:77.608,12.97');await page.getByRole('button',{name:'Search places',exact:true}).click();
 const matches=page.getByRole('list',{name:'Permitted custom areas',exact:true});await expect(matches.getByRole('listitem')).toHaveCount(2);await expect(page.getByLabel('Boundary ambiguity')).toContainText('no unique address');expect(state.lookupPoints.at(-1)).toEqual([77.608,12.97]);
 await page.getByRole('button',{name:'Inspect area '+id,exact:true}).click();await expect(page.getByRole('article',{name:'Selected permitted area'})).toContainText(canary);
 await page.getByRole('button',{name:'Clear search',exact:true}).click();await expect(matches).toHaveCount(0);
 await reverseAt(page);await expect(matches.getByRole('listitem')).toHaveCount(2);expect(state.lookupPoints.at(-1)).toEqual([77.603,12.977]);const repeated=state.lookupPoints.length;await page.getByRole('button',{name:'Reverse lookup',exact:true}).click();await expect.poll(()=>state.lookupPoints.length).toBeGreaterThan(repeated);
 const before=state.lookupPoints.length;await page.getByRole('button',{name:'Reverse on map',exact:true}).click();const canvas=page.getByLabel('Projection test map',{exact:true}).locator('canvas');await canvas.scrollIntoViewIfNeeded();
 await page.evaluate(()=>{const m=(window as any).__projectionMap;m.getCanvas().addEventListener('click',(e:MouseEvent)=>{const box=m.getCanvas().getBoundingClientRect(),expected=m.unproject([e.clientX-box.left,e.clientY-box.top]);(window as any).__observedProjectionClick=[expected.lng,expected.lat];},{once:true});});
 await canvas.click({position:{x:320,y:240}});
 await expect.poll(()=>state.lookupPoints.length).toBeGreaterThan(before);await expect(matches.getByRole('listitem')).toHaveCount(2);const actual=state.lookupPoints.at(-1)!,expected=await page.evaluate(()=>(window as any).__observedProjectionClick);expect(actual[0]).toBeCloseTo(expected[0],5);expect(actual[1]).toBeCloseTo(expected[1],5);
 expect(page.url()).not.toContain(id);await page.screenshot({path:test.info().outputPath('boundary-map-workflow.png'),fullPage:true});
});
test('boundary lookup pages every permitted result and rejects duplicate malformed summaries',async({page,audit})=>{
 const state=await fixture(page,'boundaries');state.paged=true;await reverseAt(page);const matches=page.getByRole('list',{name:'Permitted custom areas'});await expect(matches.getByRole('listitem')).toHaveCount(20);await expect(page.getByText('This page is not the complete boundary answer.',{exact:false})).toBeVisible();await page.getByRole('button',{name:'Next boundary matches',exact:true}).click();await expect(matches.getByRole('listitem')).toHaveCount(1);await expect(matches).toContainText('000000000730');
 state.empty=true;await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(page.getByRole('status',{name:'Boundary lookup status'})).toContainText('does not establish a unique address');
 state.empty=false;state.malformed=true;await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(matches).toHaveCount(0);await expect(page.getByRole('status',{name:'Boundary lookup status'})).toContainText('access changed');state.malformed=false;state.cacheable=true;await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(matches).toHaveCount(0);
});
test('boundary lookup cancellation actor changes and revocation cannot restore late private matches',async({page,audit})=>{
 const state=await fixture(page,'boundaries');let release!:()=>void,captured!:()=>void;const held=new Promise<void>(r=>release=r),got=new Promise<void>(r=>captured=r);
 await page.route('**/api/v1/areas/at-point?**',async request=>{captured();await held;try{await request.fulfill({headers:{'Cache-Control':'private, no-store'},json:{items:[{id,revision:1}]}});}catch{/* cancelled private read */}});
 await reverseAt(page);await got;await page.getByRole('button',{name:'Cancel boundary lookup',exact:true}).click();release();await page.unroute('**/api/v1/areas/at-point?**');await expect(page.getByRole('list',{name:'Permitted custom areas'})).toHaveCount(0);
 await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'}).getByRole('listitem')).toHaveCount(2);state.actor=other;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'})).toHaveCount(0);
 await page.getByRole('button',{name:'Check permitted boundaries',exact:true}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'}).getByRole('listitem')).toHaveCount(1);state.denied=true;await page.getByRole('button',{name:'Check fixture access'}).click();await expect(page.getByRole('list',{name:'Permitted custom areas'})).toHaveCount(0);await expect(page.getByLabel('Public fixture')).toBeVisible();
});
async function coloredPixels(page:Page,rgb:number[]){
 const image=PNG.sync.read(await page.getByLabel('Projection test map',{exact:true}).screenshot({animations:'disabled'}));let count=0;
 for(let i=0;i<image.data.length;i+=4)if(rgb.every((v,j)=>Math.abs(image.data[i+j]-v)<4))count++;
 return count;
}
async function sourceFeatures(page:Page,source:string){return page.evaluate(key=>{const s=(window as any).__projectionMap.getSource(key);const data=s?.serialize().data;return data&&typeof data==='object'?data.features.length:0;},source);}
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
