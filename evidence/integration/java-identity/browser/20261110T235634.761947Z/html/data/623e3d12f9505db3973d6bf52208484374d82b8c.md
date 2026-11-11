# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: boundaries.spec.ts >> original P11-T007 retains permitted ambiguity through real coordinate reverse and map-click inputs
- Location: maps-live/boundaries.spec.ts:88:1

# Error details

```
Error: P11-T007: exact shared boundary retains every permitted custom match

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 0

  Array [
    "d91106ad-3c81-8703-9204-825496340ab2",
-   "dd2682bd-bf30-8981-9cf4-5d83e4d40af7",
  ]
```

# Test source

```ts
  1   | import {test,expect,type BrowserContext,type Page} from '@playwright/test';
  2   | import {appendFile} from 'node:fs/promises';
  3   | import {origin,phone,authority,uuid,fixtureOwner,signIn,session,logout,sql} from './fixtures';
  4   | 
  5   | // Independent authored fixture: both postal polygons already share x=77.62.
  6   | // Keeping these tiny inputs here includes every byte in the runner's existing
  7   | // frozen .ts inventory without changing earlier accepted fixture/harness bytes.
  8   | const point=[77.62,12.975] as const;
  9   | const postalCodes=['123456','234567'];
  10  | const polygon=(west:number,east:number)=>({type:'Polygon',coordinates:[[[west,12.97],[east,12.97],[east,12.98],[west,12.98],[west,12.97]]]});
  11  | const authored=[{name:'Owned west boundary',geometry:polygon(77.61,77.62),attributes:{}},{name:'Owned east boundary',geometry:polygon(77.620001,77.63),attributes:{}}];
  12  | const boundaryPath='/api/v1/areas/at-point?lon='+point[0]+'&lat='+point[1]+'&limit=20';
  13  | let dispose:(()=>Promise<void>)|undefined;
  14  | test.afterEach(async()=>{test.setTimeout(30000);const work=dispose;dispose=undefined;if(work)await work();});
  15  | 
  16  | async function ready(page:Page){await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});}
  17  | async function create(page:Page,context:BrowserContext,document:typeof authored[number],ids:string[]){
  18  |  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  19  |  await page.getByText('Import area',{exact:true}).click();
  20  |  await page.getByLabel('Area import JSON',{exact:true}).fill(JSON.stringify({format:'maps-area-v1',crs:'EPSG:4326',document}));
  21  |  await page.getByRole('button',{name:'Preview import',exact:true}).click();
  22  |  await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
  23  |  await page.getByRole('button',{name:'Save as new area',exact:true}).click();
  24  |  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  25  |  const id=await page.getByLabel('Saved area',{exact:true}).inputValue();expect(id).toMatch(uuid);ids.push(id);
  26  |  const response=await context.request.get(origin+'/api/v1/areas/'+id);expect(response.status()).toBe(200);
  27  |  const value=await response.json();expect(value.id).toBe(id);expect(JSON.parse(value.document_json).geometry).toEqual(document.geometry);
  28  |  await page.getByRole('button',{name:'Close area studio',exact:true}).click();return id;
  29  | }
  30  | async function retire(context:BrowserContext,id:string){
  31  |  const response=await context.request.get(origin+'/api/v1/areas/'+id);expect(response.status()).toBe(200);const value=await response.json();
  32  |  if(value.lifecycle==='archived')return;const me=await session(context);
  33  |  const result=await context.request.post(origin+'/api/v1/areas/'+id+'/archive',{data:{},headers:{Origin:origin,'X-CSRF-Token':me.csrf,'If-Match':value.etag,'Idempotency-Key':crypto.randomUUID()}});expect(result.status()).toBe(200);
  34  | }
  35  | async function privateMatches(context:BrowserContext,expected:string[]){
  36  |  const response=await context.request.get(origin+boundaryPath);expect(response.status()).toBe(200);
  37  |  expect(response.headers()['cache-control']).toBe('private, no-store');
> 38  |  const body=await response.json();expect(body.items.map((item:{id:string})=>item.id).sort(),'P11-T007: exact shared boundary retains every permitted custom match').toEqual([...expected].sort());
      |                                                                                                                                                                     ^ Error: P11-T007: exact shared boundary retains every permitted custom match
  39  |  expect(body.next_after).toBeUndefined();
  40  |  for(const item of body.items){expect(item.revision).toBe(1);for(const key of ['name','document','document_json','geometry'])expect(item).not.toHaveProperty(key);}
  41  |  return body.items.map((item:{id:string})=>item.id);
  42  | }
  43  | async function postal(context:BrowserContext){
  44  |  const response=await context.request.get(origin+'/api/v1/countries/IN/postal-codes/at-point?lon='+point[0]+'&lat='+point[1]);expect(response.status()).toBe(200);
  45  |  const value=await response.json();expect(value.ambiguous,'P11-T007: shared postal edge must declare ambiguity').toBe(true);expect(value.matches.map((m:{postal_code:string})=>m.postal_code).sort()).toEqual(postalCodes);return value;
  46  | }
  47  | async function renderedMatches(page:Page,expected:string[]){
  48  |  const region=page.getByRole('region',{name:'Permitted boundary matches',exact:true});
  49  |  await expect(region.getByRole('list',{name:'Permitted custom areas',exact:true}).getByRole('listitem')).toHaveCount(expected.length);
  50  |  for(const id of expected)await expect(region.getByRole('button',{name:'Inspect area '+id,exact:true})).toBeVisible();
  51  |  await expect(region.getByRole('article',{name:'Selected permitted area',exact:true})).toHaveCount(0);
  52  |  await expect(region.getByRole('status',{name:'Boundary lookup status',exact:true})).toContainText(expected.length?'none is an authoritative address':'does not establish a unique address');
  53  |  if(expected.length>1)await expect(region.getByLabel('Boundary ambiguity',{exact:true})).toContainText('no unique address');
  54  | }
  55  | async function coordinate(page:Page){
  56  |  const input=page.getByRole('region',{name:'Location search',exact:true});
  57  |  await input.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('lonlat:'+point.join(','));
  58  |  await input.getByRole('button',{name:'Search places',exact:true}).click();
  59  |  await expect(input.getByRole('status',{name:'Search status',exact:true})).toHaveText('Exact coordinate selected. Postal boundaries may be ambiguous.');await ready(page);
  60  | }
  61  | async function reverse(page:Page){
  62  |  const input=page.getByRole('region',{name:'Location search',exact:true});const details=input.locator('details');if(await details.getAttribute('open')===null)await input.getByText('Reverse lookup and nearby places',{exact:true}).click();
  63  |  await input.getByLabel('Search longitude',{exact:true}).fill(String(point[0]));await input.getByLabel('Search latitude',{exact:true}).fill(String(point[1]));
  64  |  await input.getByRole('button',{name:'Reverse lookup',exact:true}).click();
  65  |  await expect(input.getByText('Confidence unassessed · ambiguity unresolved · address unverified.',{exact:true})).toBeVisible();
  66  | }
  67  | async function centerClick(page:Page){
  68  |  const canvas=page.locator('.map-canvas canvas');await canvas.scrollIntoViewIfNeeded();const box=await canvas.boundingBox();expect(box).toBeTruthy();
  69  |  await canvas.click({position:{x:box!.width/2,y:box!.height/2}});
  70  | }
  71  | async function reverseOnMap(page:Page){
  72  |  const input=page.getByRole('region',{name:'Location search',exact:true});
  73  |  await input.getByRole('button',{name:'Reverse on map',exact:true}).click();
  74  |  const response=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/reverse'&&r.status()===200);await centerClick(page);const result=await response;
  75  |  const query=new URL(result.url()).searchParams;expect(Number(query.get('lon')),'Actual clicked longitude lies on the exact shared edge').toBeCloseTo(point[0],10);expect(Number(query.get('lat'))).toBeGreaterThan(12.97);expect(Number(query.get('lat'))).toBeLessThan(12.98);
  76  |  const body=await result.json();expect(body.interpretation.address_verified).toBe(false);expect(body.interpretation.ambiguity).toBe('not_resolved');
  77  |  await expect(input.getByText('Confidence unassessed · ambiguity unresolved · address unverified.',{exact:true})).toBeVisible();
  78  | }
  79  | async function postalOnMap(page:Page){
  80  |  const controls=page.getByRole('region',{name:'Postal explorer',exact:true});await controls.getByRole('button',{name:'Find PIN on map',exact:true}).click();
  81  |  const response=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/countries/IN/postal-codes/at-point'&&r.status()===200);await centerClick(page);const reply=await response;
  82  |  expect(Number(new URL(reply.url()).searchParams.get('lon'))).toBeCloseTo(point[0],10);const body=await reply.json();expect(body.ambiguous).toBe(true);expect(body.matches.map((m:{postal_code:string})=>m.postal_code).sort()).toEqual(postalCodes);
  83  |  await expect(controls.getByRole('status',{name:'Postal status',exact:true})).toHaveText('This point touches multiple postal boundaries. Choose a PIN below.');
  84  |  for(const pin of postalCodes)await expect(controls.getByRole('button',{name:'Select PIN '+pin,exact:true})).toBeVisible();
  85  |  await expect(controls.getByRole('heading',{name:/^PIN /})).toHaveCount(0);
  86  | }
  87  | 
  88  | test('original P11-T007 retains permitted ambiguity through real coordinate reverse and map-click inputs',async({page,context,browser},info)=>{
  89  |  test.setTimeout(180000);await fixtureOwner();
  90  |  let other:BrowserContext|undefined,anonymous:BrowserContext|undefined,actorA='',actorB='',stage='sign-in';const ids:string[]=[],cleanupErrors:string[]=[],completed:string[]=[];const requests:{operation:string;status:number}[]=[];
  91  |  const journal=async(next:string)=>{stage=next;await appendFile(info.outputPath('boundary-progress.jsonl'),JSON.stringify({at:new Date().toISOString(),stage,completed})+'\n');};
  92  |  dispose=async()=>{
  93  |   await journal('cleanup');await page.close().catch(()=>{});if(other)for(const p of other.pages())await p.close().catch(()=>{});if(anonymous)await anonymous.close();
  94  |   for(const id of ids)try{await retire(context,id);}catch{cleanupErrors.push('archive');}
  95  |   for(const ctx of [context,other])if(ctx)try{await logout(ctx);}catch{cleanupErrors.push('logout');}
  96  |   if(uuid.test(actorA)&&uuid.test(actorB))try{await sql(`DELETE FROM spatial.resource_grants WHERE issuer='${authority}' AND subject='${actorB}' AND resource_id IN (${ids.map(id=>`'${id}'`).join(',')||"'00000000-0000-0000-0000-000000000000'"}); UPDATE spatial.actor_authorities SET active=false,approved=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject IN('${actorA}','${actorB}');`);}catch{cleanupErrors.push('approval');}
  97  |   if(other)await other.close();
  98  |   await info.attach('original-boundary-procedure',{body:Buffer.from(JSON.stringify({status:completed.includes('P11-T007')&&!cleanupErrors.length?'passed':'unfinished',scope:'Owned synthetic fixture; real Java sign-ins; operator permission setup separately labelled',point,postal_codes:postalCodes,custom_ids:ids,completed,requests,cleanupErrors,cleanup_passed:cleanupErrors.length===0,raw_authentication_retained:false},null,2)),contentType:'application/json'});
  99  |   expect(cleanupErrors,'Owned boundary fixtures and sessions must retire').toEqual([]);
  100 |  };
  101 |  await page.goto(origin+'/');await ready(page);await signIn(page);actorA=(await session(context)).subject;expect(actorA).toMatch(uuid);
  102 |  other=await browser.newContext({ignoreHTTPSErrors:false,viewport:{width:1280,height:1000}});const pageB=await other.newPage();other.setDefaultTimeout(7000);other.setDefaultNavigationTimeout(15000);
  103 |  await pageB.goto(origin+'/');await ready(pageB);await signIn(pageB,'9000'+String((Number(phone.slice(4))+1)%1000000).padStart(6,'0'));actorB=(await session(other)).subject;expect(actorB).toMatch(uuid);expect(actorB).not.toBe(actorA);
  104 |  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actorA}','editor',true),('${authority}','${actorB}','viewer',true) ON CONFLICT(issuer,subject) DO UPDATE SET active=true,approved=true,role=EXCLUDED.role,epoch=spatial.actor_authorities.epoch+1;`);
  105 |  await journal('authored-boundaries');await page.bringToFront();for(const document of authored)await create(page,context,document,ids);
  106 |  await sql(`INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('${ids[1]}','${authority}','${actorB}',ARRAY['read']);`);
  107 |  await journal('exact-native-contract');await privateMatches(context,ids);await privateMatches(other,[ids[1]]);await postal(context);
  108 |  const native=await context.request.get(origin+'/api/v1/search?q='+encodeURIComponent('lonlat:'+point.join(',')));expect(native.status()).toBe(200);const coordinateBody=await native.json();expect(coordinateBody.kind).toBe('coordinate');expect(coordinateBody.postal.ambiguous).toBe(true);expect(coordinateBody.postal.matches.map((m:{postal_code:string})=>m.postal_code).sort()).toEqual(postalCodes);
  109 |  for(const [label,p,expected] of [['owner',page,ids],['granted-viewer',pageB,[ids[1]]]] as const){
  110 |   await p.bringToFront();p.on('response',r=>{const path=new URL(r.url()).pathname;if(path==='/api/v1/areas/at-point'||path==='/api/v1/reverse')requests.push({operation:path.endsWith('at-point')?'custom-boundary':'reverse',status:r.status()});});
  111 |   await journal(label+'-coordinate');await coordinate(p);await renderedMatches(p,[...expected]);
  112 |   const region=p.getByRole('region',{name:'Permitted boundary matches',exact:true});
  113 |   for(const id of expected){await region.getByRole('button',{name:'Inspect area '+id,exact:true}).click();await expect(region.getByRole('article',{name:'Selected permitted area',exact:true})).toContainText(authored[ids.indexOf(id)].name);await expect(region.getByRole('article',{name:'Selected permitted area',exact:true})).toContainText('not a verified address');}
  114 |   await journal(label+'-reverse');await reverse(p);await renderedMatches(p,[...expected]);
  115 |   await journal(label+'-map-click');await reverseOnMap(p);await renderedMatches(p,[...expected]);await postalOnMap(p);completed.push(label+'-search-reverse-click');
  116 |  }
  117 |  await journal('anonymous-boundary');anonymous=await browser.newContext({ignoreHTTPSErrors:false,viewport:{width:1280,height:1000}});const anon=await anonymous.newPage();await anon.goto(origin+'/');await ready(anon);
  118 |  expect((await anonymous.request.get(origin+boundaryPath)).status()).toBe(401);await coordinate(anon);await expect(anon.getByRole('button',{name:'Check permitted boundaries',exact:true})).toBeDisabled();await expect(anon.getByRole('list',{name:'Permitted custom areas',exact:true})).toHaveCount(0);await reverse(anon);await reverseOnMap(anon);await postalOnMap(anon);completed.push('anonymous-public-only');
  119 |  expect((await other.request.get(origin+'/api/v1/areas/'+ids[0])).status(),'Ungranted area detail must remain hidden').toBe(404);
  120 |  await info.attach('boundary-map-pixels',{body:await anon.locator('.map-canvas canvas').screenshot({animations:'disabled'}),contentType:'image/png'});completed.push('P11-T007');
  121 | });
  122 | 
```