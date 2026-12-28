import {test,expect,type BrowserContext,type Page} from '@playwright/test';
import {appendFile,readFile} from 'node:fs/promises';
import {createHash,randomUUID} from 'node:crypto';
import {origin,phone,authority,uuid,fixtureOwner,signIn,session,logout,sql,scalar,loopbackReview,nationalRelease,productPath,wholePixelCentre,tallerWindow,openAreaStudio} from './fixtures';
import {dropPinAt,freeCentre,searchFor} from '../shell';

// Independent authored fixture: both postal polygons already share x=77.62.
// Keeping these tiny inputs here includes every byte in the runner's existing
// frozen .ts inventory without changing earlier accepted fixture/harness bytes.
const point=[77.62,12.975] as const;
const postalCodes=['123456','234567'];
const polygon=(west:number,east:number)=>({type:'Polygon',coordinates:[[[west,12.97],[east,12.97],[east,12.98],[west,12.98],[west,12.97]]]});
const authored=[{name:'Owned west boundary',geometry:polygon(77.61,77.62),attributes:{}},{name:'Owned east boundary',geometry:polygon(77.62,77.63),attributes:{}}];
const boundaryPath='/api/v1/areas/at-point?lon='+point[0]+'&lat='+point[1]+'&limit=20';
let dispose:(()=>Promise<void>)|undefined;
test.afterEach(async()=>{test.setTimeout(30000);const work=dispose;dispose=undefined;if(work)await work();});

async function ready(page:Page){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});}
async function create(page:Page,context:BrowserContext,document:typeof authored[number],ids:string[]){
 await openAreaStudio(page);
 await page.getByText('Import area',{exact:true}).click();
 await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document}));
 await page.getByRole('button',{name:'Preview import',exact:true}).click();
 await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
 await page.getByRole('button',{name:'Save as new area',exact:true}).click();
 await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
 const id=await page.getByLabel('Saved area',{exact:true}).inputValue();expect(id).toMatch(uuid);ids.push(id);
 const response=await context.request.get(origin+'/api/v1/areas/'+id);expect(response.status()).toBe(200);
 const value=await response.json();expect(value.id).toBe(id);expect(JSON.parse(value.document_json).geometry).toEqual(document.geometry);
 await page.getByRole('button',{name:'Close area studio',exact:true}).click();return id;
}
async function retire(context:BrowserContext,id:string){
 const response=await context.request.get(origin+'/api/v1/areas/'+id);expect(response.status()).toBe(200);const value=await response.json();
 if(value.lifecycle==='archived')return;const me=await session(context);
 const result=await context.request.post(origin+'/api/v1/areas/'+id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':me.csrf,'If-Match':value.etag,'Idempotency-Key':crypto.randomUUID()}});expect(result.status()).toBe(200);
}
async function privateMatches(context:BrowserContext,expected:string[]){
 const response=await context.request.get(origin+boundaryPath);expect(response.status()).toBe(200);
 expect(response.headers()['cache-control']).toBe('private, no-store');
 const body=await response.json();expect(body.items.map((item:{id:string})=>item.id).sort(),'P11-T007: exact shared boundary retains every permitted custom match').toEqual([...expected].sort());
 expect(body.next_after).toBeUndefined();
 for(const item of body.items){expect(item.revision).toBe(1);for(const key of ['name','document','document_json','geometry'])expect(item).not.toHaveProperty(key);}
 return body.items.map((item:{id:string})=>item.id);
}
async function postal(context:BrowserContext){
 const response=await context.request.get(origin+'/api/v1/countries/IN/postal-codes/at-point?lon='+point[0]+'&lat='+point[1]);expect(response.status()).toBe(200);
 const value=await response.json();expect(value.ambiguous,'P11-T007: shared postal edge must declare ambiguity').toBe(true);expect(value.matches.map((m:{postal_code:string})=>m.postal_code).sort()).toEqual(postalCodes);return value;
}
/** Every permitted area is named, with its revision, and none is singled out as the answer. */
async function renderedMatches(page:Page,expected:string[],ids:string[]){
 const region=page.getByRole('region',{name:'Permitted boundary matches',exact:true});
 await expect(region.getByRole('list',{name:'Permitted custom areas',exact:true}).getByRole('listitem')).toHaveCount(expected.length);
 for(const id of expected)await expect(region.getByRole('listitem').filter({hasText:authored[ids.indexOf(id)].name+' · revision 1'})).toBeVisible();
 await expect(region.getByRole('article')).toHaveCount(0);
 await expect(region.getByRole('status',{name:'Boundary lookup status',exact:true})).toContainText(expected.length?'none is an authoritative address':'does not establish a unique address');
 if(expected.length>1)await expect(region.getByLabel('Boundary ambiguity',{exact:true})).toContainText('no unique address');
}
async function coordinate(page:Page){
 const input=page.getByRole('region',{name:'Location search',exact:true});
 await searchFor(page,'lonlat:'+point.join(','));
 await expect(input.getByRole('status',{name:'Search status',exact:true})).toHaveText('This exact point is selected. More than one PIN code may cover it.');await ready(page);
}
/** A reverse lookup is a dropped pin: its card names the nearest places, the PIN boundaries and the permitted areas there. */
async function reverse(page:Page){
 await dropPinAt(page,point[0],point[1]);
 await expect(page.getByRole('region',{name:'Address',exact:true}).getByText('Confidence unassessed · ambiguity unresolved · address unverified.',{exact:true})).toBeVisible();
}
async function centerClick(page:Page){
 const at=await freeCentre(page);await page.mouse.click(at.x,at.y,{button:'right'});
}
/** Every lookup a page has had answered, from the moment it is watched. */
const answered=new WeakMap<Page,URL[]>();
function watch(page:Page){const seen:URL[]=[];answered.set(page,seen);page.on('response',r=>{if(r.status()===200)seen.push(new URL(r.url()));});}
/** Presses the map's centre and returns the product's own lookup for the pin it dropped. For an account the permitted areas are
 * asked for at every press; the address and the PIN only when the pin's point is new, for a pin at the same point keeps its
 * answers. Without an account there are no areas to ask for, so the lookup itself has to follow the press. */
async function lookupOnPress(page:Page,path:string,account:boolean):Promise<URL>{
 const at=(url:URL)=>[Number(url.searchParams.get('lon')),Number(url.searchParams.get('lat'))].join();
 const asked=page.waitForResponse(r=>productPath(r.url())===(account?'/api/v1/areas/at-point':path)&&r.status()===200);await centerClick(page);const pin=at(new URL((await asked).url()));
 const lookup=()=>answered.get(page)!.filter(url=>productPath(url.href)===path).at(-1);
 await expect.poll(()=>{const url=lookup();return url&&at(url);},{message:'The last '+path+' is for the pin just dropped',timeout:6000}).toBe(pin);
 return lookup()!;
}
async function reverseOnMap(page:Page,account=true){
 const input=page.getByRole('region',{name:'Address',exact:true});
 // Replay the exact browser-generated URL against the same product through
 // the context's request client. Chromium can discard its inspector body even
 // when capture starts at the response event.
 const click=()=>lookupOnPress(page,'/api/v1/reverse',account);
 // Back to the point with its card, as reverse() leaves it: an open search would cover a phone's map.
 if(await wholePixelCentre(page))await dropPinAt(page,point[0],point[1]);
 let clicked=await click();
 // The map's own arithmetic puts the centre within 1e-11 degrees of the edge, on either side, depending on its size. Only a
 // point exactly on the edge is in both areas, so make a phone's window taller until its centre is; a desktop map already is.
 for(let more=0;more<12&&Number(clicked.searchParams.get('lon'))!==point[0];more++){await tallerWindow(page);await dropPinAt(page,point[0],point[1]);clicked=await click();}
 const query=clicked.searchParams;expect(Number(query.get('lon')),'Actual clicked longitude lies on the exact shared edge').toBe(point[0]);expect(Number(query.get('lat'))).toBeGreaterThan(12.97);expect(Number(query.get('lat'))).toBeLessThan(12.98);
 const reply=await page.context().request.get(clicked.href);
 expect(reply.status()).toBe(200);
 const body=await reply.json();expect(body.interpretation.address_verified).toBe(false);expect(body.interpretation.ambiguity).toBe('not_resolved');
 await expect(input.getByText('Confidence unassessed · ambiguity unresolved · address unverified.',{exact:true})).toBeVisible();
}
async function postalOnMap(page:Page,account=true){
 const controls=page.getByRole('region',{name:'Postal boundaries at this point',exact:true});
 const query=(await lookupOnPress(page,'/api/v1/countries/IN/postal-codes/at-point',account)).searchParams;expect(Number(query.get('lon'))).toBe(point[0]);
 expect(Number(query.get('lat'))).toBeGreaterThan(12.97);expect(Number(query.get('lat'))).toBeLessThan(12.98);
 // postal() verifies the wire body. Use the click response and rendered choices
 // here, since Chromium may discard a cached response body from its debugger.
 await expect(controls.getByRole('status',{name:'Postal boundary lookup status',exact:true})).toHaveText('More than one PIN code covers this point, so we can\'t say which one is right.');
 for(const pin of postalCodes)await expect(controls.getByRole('button',{name:'Show boundary of PIN '+pin,exact:true})).toBeVisible();
 await expect(controls.getByRole('heading',{name:/^PIN \d/})).toHaveCount(0);
}

test('original P11-T007 retains permitted ambiguity through real coordinate reverse and map-click inputs',async({page,context,browser},info)=>{
 test.setTimeout(180000);await fixtureOwner();
 let other:BrowserContext|undefined,anonymous:BrowserContext|undefined,actorA='',actorB='',stage='sign-in';const ids:string[]=[],cleanupErrors:string[]=[],completed:string[]=[];const requests:{operation:string;status:number}[]=[];
 const journal=async(next:string)=>{stage=next;await appendFile(info.outputPath('boundary-progress.jsonl'),JSON.stringify({at:new Date().toISOString(),stage,completed})+'\n');};
 dispose=async()=>{
  await journal('cleanup');await nationalRelease(false).catch(()=>{cleanupErrors.push('release');});await page.close().catch(()=>{});if(other)for(const p of other.pages())await p.close().catch(()=>{});if(anonymous)await anonymous.close();
  for(const id of ids)try{await retire(context,id);}catch{cleanupErrors.push('archive');}
  for(const ctx of [context,other])if(ctx)try{await logout(ctx);}catch{cleanupErrors.push('logout');}
  if(uuid.test(actorA)&&uuid.test(actorB))try{await sql(`DELETE FROM spatial.resource_grants WHERE issuer='${authority}' AND subject='${actorB}' AND resource_id IN (${ids.map(id=>`'${id}'`).join(',')||"'00000000-0000-0000-0000-000000000000'"}); UPDATE spatial.actor_authorities SET active=false,approved=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');`);}catch{cleanupErrors.push('approval');}
  if(other)await other.close();
  await info.attach('original-boundary-procedure',{body:Buffer.from(JSON.stringify({status:completed.includes('P11-T007')&&!cleanupErrors.length?'passed':'unfinished',scope:'Owned synthetic fixture; real Java sign-ins; operator permission setup separately labelled',point,postal_codes:postalCodes,custom_ids:ids,completed,requests,cleanupErrors,cleanup_passed:cleanupErrors.length===0,raw_authentication_retained:false},null,2)),contentType:'application/json'});
  expect(cleanupErrors,'Owned boundary fixtures and sessions must retire').toEqual([]);
 };
 // Place search needs an attached release; areas, their boundary matches and postal lookups are offered beside it.
 await nationalRelease(true);
 await page.goto(origin+'/');await ready(page);await signIn(page);actorA=(await session(context)).subject;expect(actorA).toMatch(uuid);
 other=await browser.newContext({ignoreHTTPSErrors:loopbackReview,viewport:{width:1280,height:1000}});const pageB=await other.newPage();other.setDefaultTimeout(7000);other.setDefaultNavigationTimeout(15000);
 await pageB.goto(origin+'/');await ready(pageB);await signIn(pageB,'9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0'));actorB=(await session(other)).subject;expect(actorB).toMatch(uuid);expect(actorB).not.toBe(actorA);
 await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET active=true,approved=true,role=EXCLUDED.role,epoch=spatial.actor_authorities.epoch+1;`);
 await journal('authored-boundaries');await page.bringToFront();for(const document of authored)await create(page,context,document,ids);
 await sql(`INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('${ids[1]}','${authority}','${actorB}',ARRAY['read']);`);
 await journal('exact-native-contract');await privateMatches(context,ids);await privateMatches(other,[ids[1]]);await postal(context);
 const native=await context.request.get(origin+'/api/v1/search?q='+encodeURIComponent('lonlat:'+point.join(',')));expect(native.status()).toBe(200);const coordinateBody=await native.json();expect(coordinateBody.kind).toBe('coordinate');expect(coordinateBody.postal.ambiguous).toBe(true);expect(coordinateBody.postal.matches.map((m:{postal_code:string})=>m.postal_code).sort()).toEqual(postalCodes);
 for(const [label,p,expected] of [['owner',page,ids],['granted-viewer',pageB,[ids[1]]]] as const){
  await p.bringToFront();watch(p);p.on('response',r=>{const path=productPath(r.url());if(path==='/api/v1/areas/at-point'||path==='/api/v1/reverse')requests.push({operation:path.endsWith('at-point')?'custom-boundary':'reverse',status:r.status()});});
  await journal(label+'-coordinate');await coordinate(p);
  // The found coordinate leads to the card about that point, which holds the permitted areas there.
  await p.getByRole('group',{name:'Search route endpoint',exact:true}).getByRole('button',{name:"What's here",exact:true}).click();
  await renderedMatches(p,[...expected],ids);
  await journal(label+'-reverse');await reverse(p);await renderedMatches(p,[...expected],ids);
  await journal(label+'-map-click');await reverseOnMap(p);await renderedMatches(p,[...expected],ids);await postalOnMap(p);completed.push(label+'-search-reverse-click');
 }
 await journal('anonymous-boundary');anonymous=await browser.newContext({ignoreHTTPSErrors:loopbackReview,viewport:{width:1280,height:1000}});const anon=await anonymous.newPage();watch(anon);await anon.goto(origin+'/');await ready(anon);
 expect((await anonymous.request.get(origin+boundaryPath)).status()).toBe(401);await coordinate(anon);await reverse(anon);await expect(anon.getByRole('region',{name:'Permitted boundary matches',exact:true})).toHaveCount(0);await expect(anon.getByRole('list',{name:'Permitted custom areas',exact:true})).toHaveCount(0);await reverseOnMap(anon,false);await postalOnMap(anon,false);completed.push('anonymous-public-only');
 expect((await other.request.get(origin+'/api/v1/areas/'+ids[0])).status(),'Ungranted area detail must remain hidden').toBe(404);
 await info.attach('boundary-map-pixels',{body:await anon.locator('.map-canvas canvas').screenshot({animations:'disabled'}),contentType:'image/png'});completed.push('P11-T007');
});

test('original P07-T034 rejects private relation enumeration on the pinned postal pair',async({page,context,browser},info)=>{
 await fixtureOwner();
 const other=await browser.newContext({ignoreHTTPSErrors:loopbackReview});
 const anonymous=await browser.newContext({ignoreHTTPSErrors:loopbackReview});
 const pageB=await other.newPage();
 const ids:string[]=[],actors:string[]=[];
 const path='/api/v1/spatial/relations';
 const release='195ba853-a3af-5f31-9322-8cb6b641c21d';
 // GeographicLib WGS84 inverse for the two authored ends of the shared edge.
 const length=1106.3027373064385;
 const expectedGeometry=polygon(77.60,77.62);
 const selection={source:'postal',country_iso:'IN',release_id:release,boundary_release_id:release};
 const explicit={crs:'EPSG:4326',target:{id:'west',geometry:expectedGeometry},candidates:[{id:'east',geometry:authored[1].geometry}],limit:1};
 const postalBody={crs:'EPSG:4326',target:explicit.target,selection:{...selection,postal_codes:['234567']},limit:1};
 const observations:Record<string,unknown>={};
 const cleanupErrors:string[]=[];
 let stage='postal-release';
 try{
  const adjacent=await anonymous.request.get(origin+'/api/v1/countries/IN/postal-codes/123456/neighbors');
  expect(adjacent.status()).toBe(200);
  const pair=await adjacent.json();
  expect(pair.target.release).toMatchObject({release_id:release,boundary_release_id:release,source_kind:'synthetic'});
  // The identity is the digest of the immutable build, which names its database engine, so it is derived, not a constant.
  const build=JSON.parse(await scalar(`SELECT report FROM spatial.postal_graph_builds WHERE release_id='${release}'`));
  expect(build).toMatchObject({status:'built',release_id:release,boundary_release_id:release,algorithm_version:'postal-exact-wgs84-v1',codes:2,vertices:10,candidate_pairs:1,diagnostics:[]});
  expect(build.engine_version).toBe(await scalar('SELECT public.postgis_full_version()'));
  expect(build.relationships).toEqual([{code_low:'123456',code_high:'234567',relation:'EDGE_NEIGHBOUR',shared_border_m:expect.closeTo(length,3),distance_m:null,de9im:'FF2F11212'}]);
  const digest:string=build.result_sha256;expect(digest).toMatch(/^[0-9a-f]{64}$/);
  expect(pair.adjacency_release_id).toBe([digest.slice(0,8),digest.slice(8,12),'8'+digest.slice(13,16),'8'+digest.slice(17,20),digest.slice(20,32)].join('-'));
  expect(pair.algorithm_version).toBe('postal-exact-wgs84-v1');
  expect(pair.neighbors.map((n:{postal_code:string})=>n.postal_code)).toEqual(['234567']);
  expect(pair.neighbors[0].relation).toBe('EDGE_NEIGHBOUR');
  expect(pair.neighbors[0].shared_border_m).toBeCloseTo(length,3);
  const fixtureDir=new URL('../../fixtures/local-stack/postal/',import.meta.url);
  for(const role of ['boundaries','coverage','directory']){
   const digest=createHash('sha256').update(await readFile(new URL(role+'.json',fixtureDir))).digest('hex');
   expect(pair.target.release.sources).toContainEqual(expect.objectContaining({role,sha256:digest}));
  }
  const directory=await anonymous.request.get(origin+'/api/v1/countries/IN/postal-codes/345678');
  expect(directory.status()).toBe(200);
  expect(await directory.json()).toMatchObject({postal_code:'345678',directory_present:true,geometry_available:false,release:{release_id:release}});
  observations.releases={postal:release,adjacency:pair.adjacency_release_id,algorithm:pair.algorithm_version,sources:pair.target.release.sources.map(({role,sha256}:{role:string;sha256:string})=>({role,sha256})),expected_shared_m:length,official_shared_m:pair.neighbors[0].shared_border_m};
  stage='anonymous-admission';
  for(const data of [explicit,postalBody]){
   const response=await anonymous.request.post(origin+path,{data,headers:{Origin:origin}});
   expect(response.status()).toBe(401);
   expect(await response.json()).toEqual({code:'SIGN_IN_REQUIRED'});
  }
  observations.anonymous={explicit:401,postal:401};
  stage='real-editor-setup';
  await page.goto(origin+'/');await ready(page);await signIn(page);
  const owner=await session(context);expect(owner.subject).toMatch(uuid);actors.push(owner.subject);
  await pageB.goto(origin+'/');await ready(pageB);
  await signIn(pageB,'9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0'));
  const editor=await session(other);expect(editor.subject).toMatch(uuid);expect(editor.subject).not.toBe(owner.subject);actors.push(editor.subject);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${owner.subject}','editor',true),('${authority}','${editor.subject}','editor',true);`);
  await page.bringToFront();
  for(const document of authored)await create(page,context,document,ids);
  // B has a readable positive-control area. Only the other reference is hidden.
  await sql(`INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('${ids[1]}','${authority}','${editor.subject}',ARRAY['read']);`);
  const analyze=(client:BrowserContext,csrf:string,data:object)=>client.request.post(origin+path,{data,headers:{Origin:origin,'X-CSRF-Token':csrf}});
  const privatePair=(target:string,candidate:string)=>({crs:'EPSG:4326',private_selection:{target:{id:target,revision:1},candidates:[{id:candidate,revision:1}]},include_geometry:true,limit:1});
  const denial=async(data:object,code:string)=>{
   const response=await analyze(other,editor.csrf,data);
   expect(response.status()).toBe(404);
   const body=await response.json();
   const requestID=response.headers()['x-request-id'];
   expect(requestID).toMatch(/^[a-f0-9]{32}$/);
   expect(body).toEqual({error:{code,message:'Spatial analysis could not be completed.',request_id:requestID}});
   expect(response.headers()['cache-control']).toBe('private, no-store');
   return {status:response.status(),code,request_id:requestID};
  };
  stage='private-enumeration';
  const anonymousPrivate=await analyze(anonymous,'',privatePair(ids[0],ids[1]));
  expect(anonymousPrivate.status()).toBe(401);
  expect(await anonymousPrivate.json()).toEqual({code:'SIGN_IN_REQUIRED'});
  observations.anonymous={...observations.anonymous as object,private:anonymousPrivate.status()};
  const unknown=randomUUID();
  observations.denials={hidden_target:await denial(privatePair(ids[0],ids[1]),'SOURCE_UNAVAILABLE'),unknown_target:await denial(privatePair(unknown,ids[1]),'SOURCE_UNAVAILABLE'),hidden_candidate:await denial(privatePair(ids[1],ids[0]),'SOURCE_UNAVAILABLE'),unknown_candidate:await denial(privatePair(ids[1],unknown),'SOURCE_UNAVAILABLE'),directory_only:await denial({...postalBody,selection:{...selection,postal_codes:['345678']}},'GEOMETRY_UNAVAILABLE')};
  stage='authorized-native-oracles';
  const positive=await analyze(context,owner.csrf,privatePair(ids[0],ids[1]));
  expect(positive.status()).toBe(200);
  const privateResult=await positive.json();
  expect(privateResult).toMatchObject({total_count:1,returned_count:1,next_cursor:null,results:[{id:ids[1],relation:'EDGE_NEIGHBOUR'}]});
  expect(privateResult.results[0].shared_border_m).toBeCloseTo(length,3);
  const positiveExplicit=await analyze(other,editor.csrf,explicit);
  expect(positiveExplicit.status()).toBe(200);
  const exact=await positiveExplicit.json();
  expect(exact).toMatchObject({total_count:1,returned_count:1,next_cursor:null,results:[{id:'east',relation:'EDGE_NEIGHBOUR'}]});
  expect(exact.results[0].shared_border_m).toBeCloseTo(length,3);
  const positivePostal=await analyze(other,editor.csrf,postalBody);
  expect(positivePostal.status()).toBe(200);
  const result=await positivePostal.json();
  expect(result).toMatchObject({algorithm_version:pair.algorithm_version,release:{release_id:release,boundary_release_id:release,source_kind:'synthetic'},total_count:1,returned_count:1,next_cursor:null,results:[{id:'234567',relation:'EDGE_NEIGHBOUR'}]});
  expect(result.results[0].shared_border_m).toBeCloseTo(length,3);
  observations.authorized={private_relation:privateResult.results[0].relation,private_shared_m:privateResult.results[0].shared_border_m,explicit_relation:exact.results[0].relation,explicit_shared_m:exact.results[0].shared_border_m,postal_relation:result.results[0].relation,postal_shared_m:result.results[0].shared_border_m};
  stage='assertions-complete';
 }finally{
  await pageB.close();await page.close();
  for(const id of ids)try{await retire(context,id);}catch{cleanupErrors.push('archive');}
  for(const client of [context,other])try{await logout(client);}catch{cleanupErrors.push('logout');}
  if(actors.length)try{
   const subjects=actors.map(actor=>`'${actor}'`).join(',');
   await sql(`BEGIN; DELETE FROM spatial.resource_grants WHERE issuer='${authority}' AND subject IN (${subjects}); UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN (${subjects}); COMMIT;`);
  }catch{cleanupErrors.push('fixture-authority');}
  await other.close();await anonymous.close();
  await info.attach('postal-relation-authorization-observations',{body:JSON.stringify({stage,observations,cleanup_errors:cleanupErrors},null,2),contentType:'application/json'});
  expect(cleanupErrors).toEqual([]);
 }
});
