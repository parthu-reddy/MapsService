import {test,expect,type Page} from '@playwright/test';
import {readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {root,origin,phone,authority,uuid,command,sql,fixtureOwner,terrainAdmission,signIn,session,logout} from './fixtures';
test('real Java sign-in saves and reloads a private area then clears access across tabs',async({page,context},info)=>{
 await fixtureOwner();
 const audit:{operation:string;status:number}[]=[];let subject='',granted=false,other:Page|undefined,terrainWithdrawn=false,terrainCredentials=false;let terrainPNG=0;
 page.on('request',async request=>{if(new URL(request.url()).pathname.startsWith('/terrain/')){const headers=await request.allHeaders();terrainCredentials ||= !!headers.cookie||!!headers.authorization||!!headers['x-csrf-token'];}});
 page.on('response',response=>{
  const pathname=new URL(response.url()).pathname;
  if(pathname.startsWith('/terrain/')&&pathname.endsWith('.png')&&response.status()===200)terrainPNG++;
  const operation=pathname.startsWith('/api/v1/maps-session/')?'session':pathname.startsWith('/api/v1/area-editor/')?'area_preview':pathname.startsWith('/api/v1/areas')?'area':null;
  if(operation)audit.push({operation,status:response.status()});
 });
 try{
  await page.goto(origin+'/');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await signIn(page);
  const me=await session(context);
  if(!me.authenticated||me.authority!==authority||!uuid.test(me.subject))throw Error('Real Java identity scope mismatch');
  subject=me.subject;
  // This operator-only fixture prerequisite is separate from the rendered login.
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','editor',true) ON CONFLICT (issuer,subject) DO UPDATE SET role='editor',approved=true,active=true,epoch=spatial.actor_authorities.epoch+1;`);granted=true;
  await expect(page.getByRole('status',{name:'Elevation status',exact:true}),'Configured local terrain must be available').toContainText('Elevation available');
  await expect(page.getByLabel('Elevation source',{exact:true})).toContainText('Owned analytic elevation fixture');
  await page.getByRole('checkbox',{name:'Hillshade',exact:true}).check();
  await expect(page.getByRole('status',{name:'Elevation display',exact:true})).toHaveText('Hillshade shown.',{timeout:25000});
  await page.getByRole('checkbox',{name:'Terrain',exact:true}).check();
  await expect(page.getByRole('status',{name:'Elevation display',exact:true})).toHaveText('Terrain and hillshade shown.',{timeout:25000});
  expect(terrainPNG).toBeGreaterThan(0);expect(terrainCredentials).toBe(false);
  await terrainAdmission(false);terrainWithdrawn=true;
  await expect(page.getByRole('status',{name:'Elevation status',exact:true})).toContainText('Elevation is unavailable',{timeout:10000});
  await expect(page.getByRole('checkbox',{name:'Terrain',exact:true})).not.toBeChecked();
  await expect(page.getByRole('checkbox',{name:'Hillshade',exact:true})).not.toBeChecked();
  await terrainAdmission(true);terrainWithdrawn=false;
  await page.getByRole('button',{name:'Check elevation',exact:true}).click();
  await expect(page.getByRole('status',{name:'Elevation status',exact:true})).toContainText('Elevation available');
  const fixture=JSON.parse(await readFile(path.join(root,'tests/fixtures/areas/repair-consent.json'),'utf8'));
  const document=fixture.valid_document_json as string;
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByText('Import area',{exact:true}).click();
  await page.getByLabel('Area import JSON',{exact:true}).fill('{"format":"maps-area-v1","crs":"EPSG:4326","document":'+document+'}');
  await page.getByRole('button',{name:'Preview import',exact:true}).click();
  await page.getByRole('button',{name:'Use imported draft',exact:true}).click();
  await page.getByRole('button',{name:'Save area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  const area=await page.getByLabel('Saved area',{exact:true}).inputValue();
  if(!uuid.test(area))throw Error('Saved private area identity unavailable');
  const resourcePath='/api/v1/resources/'+area;
  const exports=page.getByRole('region',{name:'Saved area export job',exact:true});
  await expect(exports,'Saved area must offer current-person export jobs').toBeVisible();
  const queued=page.waitForResponse(response=>new URL(response.url()).pathname==='/api/v1/resources/'+area+'/export-jobs');
  await exports.getByRole('button',{name:'Create export request',exact:true}).click();
  const queuedResponse=await queued;expect(queuedResponse.status()).toBe(202);const exportJob=(await queuedResponse.json()).id as string;expect(exportJob).toMatch(uuid);
  await expect(exports.getByRole('status',{name:'Export job status',exact:true})).toContainText('queued');
  await exports.getByRole('button',{name:'Generate export',exact:true}).click();
  await expect(exports.getByRole('status',{name:'Export job status',exact:true})).toContainText('generated');
  await exports.getByRole('button',{name:'Read export result',exact:true}).click();
  const exported=await exports.getByLabel('Generated export JSON',{exact:true}).inputValue();expect(exported).toContain('0.12345678901234567890123456789');
  const downloadReady=page.waitForEvent('download');
  await exports.getByRole('button',{name:'Download export file',exact:true}).click();
  const download=await downloadReady;const stream=await download.createReadStream();if(!stream)throw Error('Owned export download unavailable');const chunks:Buffer[]=[];for await(const chunk of stream)chunks.push(Buffer.from(chunk));expect(Buffer.concat(chunks).toString('utf8')).toBe(exported);await download.delete();
  expect((await context.request.post(origin+'/api/v1/resource-jobs/'+exportJob+'/execute',{headers:{Origin:origin,'X-CSRF-Token':'x'.repeat(43)}})).status()).toBe(403);
  await exports.getByRole('button',{name:'Read export result',exact:true}).click();
  await expect(exports.getByLabel('Generated export JSON',{exact:true})).toHaveValue(exported);
  // This explicit operator fixture security change invalidates the old artifact.
  await sql(`UPDATE spatial.resource_authorities SET epoch=epoch+1 WHERE id='${area}';`);
  expect((await context.request.get(origin+'/api/v1/resource-jobs/'+exportJob+'/download')).status()).toBe(404);
  await expect(exports.getByLabel('Generated export JSON',{exact:true}),'Revoked artifact epoch must clear the visible export').toHaveCount(0,{timeout:10000});

  const label=JSON.parse(document).name as string;
  const search=await context.request.get(origin+'/api/v1/search/resources?q='+encodeURIComponent(label));
  expect(search.status(),'Signed-in resource search must reach the area adapter').toBe(200);
  const visible=(await search.json()).items as {id:string;label:string}[];
  expect(visible.some(item=>item.id===area&&item.label===label)).toBe(true);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  const content=page.getByRole('region',{name:'Private content search',exact:true});
  await expect(content,'Private saved-area content search must be available separately from public places').toBeVisible();
  await content.getByLabel('Private saved area name',{exact:true}).fill(label);
  await content.getByRole('button',{name:'Search my areas',exact:true}).click();
  await expect(content.getByRole('list',{name:'Private search matches',exact:true})).toContainText(label);
  await content.getByRole('button',{name:'Inspect saved area '+area,exact:true}).click();
  await expect(content.getByRole('article',{name:'Private search area details',exact:true})).toContainText(label);
  await content.getByLabel('Private saved area name',{exact:true}).fill(label+' changed');
  await expect(content.getByRole('list',{name:'Private search matches',exact:true})).toHaveCount(0);
  await expect(content.getByRole('article',{name:'Private search area details',exact:true})).toHaveCount(0);
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();
  await page.getByLabel('Saved area',{exact:true}).selectOption(area);
  await page.getByRole('button',{name:'Load selected area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Loaded saved revision 1');
  const resource=await context.request.get(origin+resourcePath);
  expect(resource.status()).toBe(200);
  expect((await resource.text()).includes('0.12345678901234567890123456789')).toBe(true);
  // This tile covers the fixed synthetic import fixture's southwest vertex.
  const tilePath=resourcePath+'/tiles/12/2930/1899.mvt';
  const tile=await context.request.get(origin+tilePath);
  expect(tile.status()).toBe(200);
  expect(tile.headers()['content-type']).toBe('application/vnd.mapbox-vector-tile');
  expect((await tile.body()).length).toBeGreaterThan(0);
  const geometry=JSON.parse(await readFile(path.join(root,'tests/fixtures/local-stack/postal/boundaries.json'),'utf8')).features[0].geometry;
  const analysis={crs:'EPSG:4326',target:{id:'target',geometry},candidates:[{id:'same',geometry}],limit:1};
  const relation=await context.request.post(origin+'/api/v1/spatial/relations',{headers:{Origin:origin,'X-CSRF-Token':me.csrf},data:analysis});
  expect(relation.status(),'Current approved Java principal must reach the existing relations analyzer').toBe(200);
  expect((await relation.json()).results[0].relation).toBe('IDENTICAL');

  await page.getByRole('button',{name:'Save as new area',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Saved revision 1');
  const comparison=await page.getByLabel('Saved area',{exact:true}).inputValue();expect(comparison).not.toBe(area);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  const relations=page.getByRole('region',{name:'Spatial relations',exact:true});
  await expect(relations,'Saved-area relations must offer rendered controls').toBeVisible();
  await relations.getByRole('button',{name:'Refresh analysis areas',exact:true}).click();
  await expect(relations.getByRole('status',{name:'Analysis status',exact:true})).toContainText('Choose a target');
  await relations.getByLabel('Analysis target area',{exact:true}).selectOption(area);
  await relations.getByLabel('Compare area '+comparison,{exact:true}).check();
  await relations.getByRole('button',{name:'Analyze saved areas',exact:true}).click();
  await expect(relations.getByRole('list',{name:'Spatial relation results',exact:true}),'Current selected saved areas must be analyzed through the Java guard').toContainText('IDENTICAL');
  await relations.getByLabel('Analysis target area',{exact:true}).selectOption(comparison);
  await expect(relations.getByRole('list',{name:'Spatial relation results',exact:true})).toHaveCount(0);
  await relations.getByLabel('Analysis target area',{exact:true}).selectOption(area);
  await relations.getByLabel('Compare area '+comparison,{exact:true}).check();
  await relations.getByRole('button',{name:'Analyze saved areas',exact:true}).click();
  await expect(relations.getByRole('list',{name:'Spatial relation results',exact:true})).toContainText('IDENTICAL');
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByRole('button',{name:'Archive saved area',exact:true}).click();
  await expect(page.getByLabel('Saved area revision',{exact:true})).toContainText('archived');
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await expect(relations.getByRole('list',{name:'Spatial relation results',exact:true}),'Changed private area must clear its analysis immediately').toHaveCount(0);
  await expect(relations.getByLabel('Analysis target area',{exact:true}).locator('option')).toHaveCount(1);

  await page.reload();
  await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByRole('button',{name:'Refresh saved areas',exact:true}).click();
  await expect(page.getByRole('status',{name:'Persistence status',exact:true})).toContainText('Choose an area');
  await page.getByLabel('Saved area',{exact:true}).selectOption(area);
  await page.getByRole('button',{name:'Load selected area',exact:true}).click();
  await expect(page.getByLabel('Saved area revision',{exact:true})).toContainText('revision 1');
  await page.getByRole('button',{name:'Export canonical area',exact:true}).click();
  expect((await page.getByLabel('Canonical export JSON',{exact:true}).inputValue()).includes('0.12345678901234567890123456789')).toBe(true);
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  await page.getByRole('checkbox',{name:/My areas/}).check();
  await expect(page.getByRole('status',{name:'Private areas status',exact:true}),'Private area overlay must reach the authorised adapter').toHaveText('1 private areas checked.');
  await expect(page.getByRole('list',{name:'Private areas',exact:true}).locator('[data-area-id="'+area+'"]')).toBeVisible();
  await page.getByRole('button',{name:'Open area studio',exact:true}).click();
  await page.getByRole('button',{name:'Archive saved area',exact:true}).click();
  await expect(page.getByLabel('Saved area revision',{exact:true})).toContainText('archived');
  await page.getByRole('button',{name:'Close area studio',exact:true}).click();
  other=await context.newPage();await other.goto(origin+'/');
  await expect(other.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
  let publicSearchCredentials=false;
  page.on('request',async request=>{
   if(/^\/api\/v1\/(?:search|reverse|pois|features\/[^/]+)$/.test(new URL(request.url()).pathname)){
    const headers=await request.allHeaders();publicSearchCredentials ||= !!headers.cookie||!!headers.authorization||!!headers['x-csrf-token'];
   }
  });
  const placeSearch=page.getByRole('region',{name:'Location search',exact:true});
  await placeSearch.getByLabel('Place, address, PIN or coordinate',{exact:true}).fill('Meridian Test Cafe');
  await placeSearch.getByRole('button',{name:'Search places',exact:true}).click();
  await expect(placeSearch.getByRole('button',{name:'Select osm:node:101',exact:true}),'Native public search must return its source-backed candidate').toBeVisible();
  await placeSearch.getByRole('button',{name:'Select osm:node:101',exact:true}).click();
  await expect(placeSearch.getByLabel('Selected search detail',{exact:true})).toContainText('Meridian Test Cafe');
  const canonical=page.getByRole('region',{name:'Canonical feature detail',exact:true});
  await expect(canonical,'Selected search must offer canonical details without a release-host fixture').toBeVisible();
  await canonical.getByRole('button',{name:'Load source detail',exact:true}).click();
  await expect(canonical.getByRole('status',{name:'Source feature status',exact:true})).toHaveText('Source detail loaded from the selected search release.');
  await expect(canonical).toContainText('osm:node:101');
  await expect(canonical).toContainText('Meridian Test Cafe');
  const reverseControls=placeSearch.getByText('Reverse lookup and nearby places',{exact:true});
  await reverseControls.focus();await reverseControls.press('Enter');
  await placeSearch.getByLabel('Search longitude',{exact:true}).fill('77.6');
  await placeSearch.getByLabel('Search latitude',{exact:true}).fill('12.98');
  await placeSearch.getByRole('button',{name:'Reverse lookup',exact:true}).click();
  await expect(placeSearch.getByRole('button',{name:'Select osm:node:101',exact:true})).toBeVisible();
  await placeSearch.getByRole('button',{name:'Find nearby places',exact:true}).click();
  await expect(placeSearch.getByRole('button',{name:'Select osm:node:101',exact:true})).toBeVisible();
  await expect(placeSearch).toContainText('Synthetic candidate · not admitted for production');
  expect(publicSearchCredentials,'Public discovery must omit person credentials while signed in').toBe(false);
  await placeSearch.getByRole('button',{name:'Clear search',exact:true}).click();
  await page.screenshot({path:info.outputPath('signed-in-synthetic-map.png'),animations:'disabled'});
  await page.getByRole('button',{name:'Sign out',exact:true}).click();
  await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
  await expect(other.getByRole('button',{name:'Sign out',exact:true})).toHaveCount(0);
  expect((await context.request.get(origin+'/api/v1/areas/'+area)).status()).toBe(401);
  expect((await context.request.get(origin+resourcePath)).status()).toBe(401);
  expect((await context.request.get(origin+tilePath)).status()).toBe(401);
  await expect(content.getByLabel('Private saved area name',{exact:true}),'Sign-out must erase private search input').toHaveValue('');
  expect((await context.request.post(origin+'/api/v1/spatial/relations',{headers:{Origin:origin,'X-CSRF-Token':me.csrf},data:analysis})).status()).toBe(401);

  await page.reload();await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await page.screenshot({path:info.outputPath('signed-out-synthetic-map.png'),animations:'disabled'});
  const data=await page.evaluate(()=>({local:Object.keys(localStorage),session:Object.keys(sessionStorage),url:location.href,credentialStored:[...Object.values(localStorage),...Object.values(sessionStorage)].some(v=>/^[0-9]{6}$|^[A-Za-z0-9_-]{43}$|^[0-9a-f]{64}$|^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(v))}));
  expect(data.url).toBe(origin+'/');expect(data.local.some(k=>/jwt|token|credential|otp/i.test(k))).toBe(false);
  expect(data.session.some(k=>/jwt|token|credential|otp/i.test(k))).toBe(false);
  expect(data.credentialStored).toBe(false);
  // Extend the existing public postal journey through this Java gateway stack.
  const postal=page.getByRole('region',{name:'Postal explorer',exact:true});
  const postalState=page.getByRole('status',{name:'Postal status',exact:true});
  let cookieSent=false;
  page.on('request',request=>{if(new URL(request.url()).pathname.startsWith('/api/v1/countries/IN/postal-codes/'))cookieSent ||= !!request.headers().cookie;});
  await page.getByLabel('Indian PIN',{exact:true}).fill('123456');
  await page.getByRole('button',{name:'Search PIN',exact:true}).click();
  await expect(postalState,'Configured local postal service must load the exact neighbour graph').toHaveText('Postal boundary and exact neighbours loaded.');
  await expect(page.getByLabel('Postal page count',{exact:true})).toHaveText('Showing 1 of 1 edge neighbours.');
  await postal.getByRole('button',{name:'Select PIN 234567',exact:true}).click();
  await expect(postal.getByRole('heading',{name:'PIN 234567',exact:true})).toBeVisible();
  await expect(postalState).toHaveText('Postal boundary and exact neighbours loaded.');
  await postal.getByText('Postal sources and release',{exact:true}).click();
  await expect(postal).toContainText('Synthetic engineering data; these are not actual India boundaries.');
  await expect(postal).toContainText('Source date: Unknown');
  await page.getByLabel('Indian PIN',{exact:true}).fill('345678');
  await page.getByRole('button',{name:'Search PIN',exact:true}).click();
  await expect(postalState).toHaveText('This PIN is known, but its boundary is unavailable. Neighbours cannot be determined.');
  await page.getByLabel('Indian PIN',{exact:true}).fill('999999');
  await page.getByRole('button',{name:'Search PIN',exact:true}).click();
  await expect(postalState).toHaveText('This PIN is unknown in the selected directory.');
  expect(cookieSent,'Public postal reads must omit account cookies').toBe(false);

 }finally{
  if(terrainWithdrawn)await terrainAdmission(true);
  const field=page.getByLabel('Verification code',{exact:true});if(await field.count())await field.fill('').catch(()=>{});
  await page.screenshot({path:info.outputPath('final-masked.png'),mask:[page.getByLabel('Phone number',{exact:true}),page.getByLabel('Verification code',{exact:true})],animations:'disabled'}).catch(()=>{});
  await writeFile(info.outputPath('safe-http-statuses.json'),JSON.stringify(audit,null,2));
  await other?.close();
  // Keep immutable domain/audit history until the owned fixture DB is removed.
  // End every issued session and withdraw only this synthetic actor's grant.
  try{await logout(context);}finally{if(granted&&uuid.test(subject))await sql(`UPDATE spatial.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject='${subject}';`);}
 }
});

test('real native directions save exact private paths and road notes through Java authority',async({page,context},info)=>{
 await fixtureOwner();let analysisCredentials=false,analysisHeaderFailure=false;const analysisHeaders:Promise<void>[]=[];const analysisOperations=new Set<string>();
 page.on('request',request=>{if(/^\/api\/v1\/routes\/(?:matrix|optimise|isochrones|match|elevation|analyses\/capabilities)$/.test(new URL(request.url()).pathname))analysisHeaders.push(request.allHeaders().then(h=>{analysisCredentials ||= !!h.cookie||!!h.authorization||!!h['x-csrf-token'];}).catch(()=>{analysisHeaderFailure=true;}));});
 page.on('response',response=>{const name=new URL(response.url()).pathname.split('/').pop()!;if(['matrix','optimise','isochrones','match','elevation'].includes(name)&&response.status()===200)analysisOperations.add(name);});
 await fixtureOwner();let subject='',granted=false;const road='71000000-0000-4000-8000-000000000001';
 const audit:{operation:string;status:number}[]=[];
 page.on('response',response=>{const p=new URL(response.url()).pathname;for(const operation of ['saved-routes','roads','road-metadata','inspection'])if(p.startsWith('/api/v1/'+operation))audit.push({operation,status:response.status()});});
 try{
  await page.goto(origin+'/');await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await signIn(page);const me=await session(context);if(!me.authenticated||me.authority!==authority||!uuid.test(me.subject))throw Error('Real Java identity scope mismatch');subject=me.subject;
  // Operator fixture prerequisites, separate from rendered sign-in and edits.
  await sql(`INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','editor',true) ON CONFLICT (issuer,subject) DO UPDATE SET role='editor',approved=true,active=true,epoch=routing.actor_authorities.epoch+1; INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${subject}',ARRAY['read','edit']) ON CONFLICT(resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions;`);granted=true;
  await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
  await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Choose stops');
  for(const [i,lon] of [[1,'77.65'],[2,'77.655']] as const){await page.getByLabel('Stop '+i+' longitude',{exact:true}).fill(lon);await page.getByLabel('Stop '+i+' latitude',{exact:true}).fill('12.95');}
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();
  await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');
  await expect(page.getByText('Routing analyses',{exact:true}),'Core routing analysis panel must be available').toBeVisible();
  await page.getByText('Routing analyses',{exact:true}).click();
  await page.getByRole('button',{name:'Check analysis availability',exact:true}).click();
  await expect(page.getByRole('status',{name:'Routing analysis status',exact:true})).toContainText('Analysis availability checked');
  const analysis=page.getByRole('combobox',{name:'Routing analysis',exact:true}),runAnalysis=page.getByRole('button',{name:'Run analysis',exact:true}),analysisStatus=page.getByRole('status',{name:'Routing analysis status',exact:true});
  for(const [kind,ready] of [['matrix','Matrix ready.'],['optimise','Stop order ready.'],['isochrones','Contours ready.'],['match','Trace match ready.'],['elevation','Elevation profile ready.']] as const){
   await analysis.selectOption(kind);
   await expect(page.getByRole('region',{name:'Analysis results',exact:true}),'Changing the analysis must clear its previous result').toHaveCount(0);
   await expect(page.getByLabel('Selected analysis availability',{exact:true})).toContainText('Available with synthetic data.');
   await runAnalysis.click();
   await expect(analysisStatus,`Real ${kind} analysis must reach its verified result`).toContainText(ready,{timeout:25000});
   if(kind==='matrix')await expect(page.getByRole('table',{name:'Directed distance and time matrix',exact:true}).getByRole('row')).toHaveCount(3);
   if(kind==='optimise')await expect(page.getByLabel('Ordered stop occurrences',{exact:true})).toHaveText('1 → 2');
   if(kind==='isochrones')await expect(page.getByText('Contours are shown in purple on the map.',{exact:true})).toBeVisible();
   if(kind==='match')await expect(page.getByText('The matched path is shown in purple on the map.',{exact:true})).toBeVisible();
   if(kind==='elevation'){
    await expect(page.getByLabel('Route elevation source',{exact:true})).toContainText('450 m resolution');
    await expect(page.getByRole('table',{name:'Elevation samples (m)',exact:true})).toContainText('sampled nearest');
   }
  }
  await Promise.all(analysisHeaders);expect(analysisHeaderFailure,'Analysis header observations must finish').toBe(false);
  expect([...analysisOperations].sort()).toEqual(['elevation','isochrones','match','matrix','optimise']);expect(analysisCredentials,'Public analyses must omit account credentials even while signed in').toBe(false);
  await page.getByLabel('Height unit',{exact:true}).selectOption('ft');
  await expect(page.getByRole('region',{name:'Analysis results',exact:true})).toHaveCount(0);
  await page.getByText('Route data and identity',{exact:true}).click();
  const calculatedMetadata=page.getByRole('region',{name:'Calculated route road metadata',exact:true});
  await expect(calculatedMetadata,'Native binding must offer calculated-route metadata').toBeVisible();
  await calculatedMetadata.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();
  await expect(calculatedMetadata).toContainText('No permitted metadata for this selection.');
  const selectedDirection=await page.getByLabel('Selected route identity',{exact:true}).textContent();
  if(!selectedDirection||!/^sha256:[a-f0-9]{64}$/.test(selectedDirection))throw Error('Rendered native direction identity unavailable');
  await expect(page.getByLabel('New saved route name',{exact:true}),'Native calculation must offer saving').toBeVisible();
  await page.getByLabel('New saved route name',{exact:true}).fill('Owned native route');await page.getByRole('button',{name:'Save selected route',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('Owned native route');
  const id=await page.getByLabel('Saved route reference',{exact:true}).inputValue();if(!uuid.test(id))throw Error('Saved route reference unavailable');
  let saved=await (await context.request.get(origin+'/api/v1/saved-routes/'+id)).json();
  if(JSON.parse(saved.path_json).direction.id!==selectedDirection)throw Error('Saved path differs from selected native calculation');const pathHash=saved.path_sha256;
  await page.getByLabel('Annotation fields (JSON)',{exact:true}).fill('{"exact":0.12345678901234567890123456789,"note":"Owned path note"}');await page.getByRole('button',{name:'Add path annotation',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 2');
  const savedRoadMetadata=page.getByRole('region',{name:'Saved path road metadata',exact:true});
  await savedRoadMetadata.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();
  await expect(savedRoadMetadata).toContainText('No permitted metadata for this selection.');
  const notes=page.getByRole('region',{name:'Saved path notes',exact:true});await notes.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(notes).toContainText('0.12345678901234567890123456789');
  await page.reload();await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
  await page.getByLabel('Saved route reference',{exact:true}).fill(id);await page.getByRole('button',{name:'Load saved route',exact:true}).click();await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 2');
  saved=await (await context.request.get(origin+'/api/v1/saved-routes/'+id)).json();if(saved.path_sha256!==pathHash||saved.annotations.length!==1)throw Error('Reload recalculated path or lost annotation');
  await expect(page.getByRole('button',{name:'Archive saved route',exact:true}),'Current saved path must offer archive').toBeVisible();
  await page.getByRole('button',{name:'Archive saved route',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 3');
  await expect(page.getByRole('status',{name:'Saved route status',exact:true})).toContainText('archived');
  await expect(page.getByRole('region',{name:'Saved path notes',exact:true})).toHaveCount(0);
  await page.getByRole('button',{name:'Restore saved route',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 4');
  saved=await (await context.request.get(origin+'/api/v1/saved-routes/'+id)).json();
  expect(saved.state).toBe('active');expect(saved.path_sha256).toBe(pathHash);expect(saved.annotations).toHaveLength(1);
  const roads=page.getByRole('region',{name:'Road sections',exact:true});await roads.getByRole('button',{name:'Open road selector',exact:true}).click();await roads.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roads.getByLabel('Road catalogue',{exact:true}).selectOption(road);await roads.getByRole('button',{name:'Load road',exact:true}).click();
  await expect(roads.getByLabel('Road start percent',{exact:true})).toBeVisible();await roads.getByLabel('Road start percent',{exact:true}).fill('25.1234');await roads.getByLabel('Road end percent',{exact:true}).fill('74.8765');
  await roads.getByRole('button',{name:'Add directed interval',exact:true}).click();await roads.getByRole('button',{name:'Preview road selection',exact:true}).click();await expect(roads.getByRole('button',{name:'Save road section',exact:true})).toBeEnabled();await roads.getByRole('button',{name:'Save road section',exact:true}).click();
  await expect(roads.getByRole('status',{name:'Road selection status',exact:true})).toContainText('Saved private road section');
  const section=await roads.getByLabel('Saved section reference',{exact:true}).inputValue();if(!uuid.test(section))throw Error('Saved road section reference unavailable');
  const editor=roads.getByRole('region',{name:'Metadata editor',exact:true});await editor.getByRole('button',{name:'New metadata record',exact:true}).click();await editor.getByLabel('Metadata attributes JSON',{exact:true}).fill('{"exact":0.98765432109876543210987654321,"note":"Owned road note"}');await editor.getByRole('button',{name:'Save metadata',exact:true}).click();await expect(editor.getByRole('status',{name:'Metadata status',exact:true})).toContainText('Saved metadata revision 1');
  const inspector=roads.getByRole('region',{name:'Selected road metadata',exact:true});await inspector.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();await expect(inspector).toContainText('0.98765432109876543210987654321');
  const persisted=await (await context.request.get(origin+'/api/v1/roads/sections/'+section)).json();const binding=JSON.parse(persisted.document_json);if(binding.selection.spans[0].from_ppm!==251234||binding.selection.spans[0].to_ppm!==748765)throw Error('Road interval precision changed');
  const restoredRead=page.waitForResponse(response=>{
   const path=new URL(response.url()).pathname;
   return path==='/api/v1/roads/sections/'+section&&response.request().method()==='GET';
  });
  await page.reload();
  expect((await restoredRead).status()).toBe(200);
  await expect(roads.getByRole('status',{name:'Road selection status',exact:true})).toContainText('Saved section restored from reference.');
  await expect(roads.getByLabel('Saved section reference',{exact:true})).toHaveValue(section);
  await inspector.getByRole('button',{name:'Inspect matching metadata',exact:true}).click();
  await expect(inspector).toContainText('0.98765432109876543210987654321');
  await page.getByRole('button',{name:'Sign out',exact:true}).click();await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
  for(const p of ['saved-routes/'+id,'roads/sections/'+section,'inspection/road-sections/'+section+'/1'])expect((await context.request.get(origin+'/api/v1/'+p)).status()).toBe(401);
 }finally{
  const field=page.getByLabel('Verification code',{exact:true});if(await field.count())await field.fill('').catch(()=>{});
  await page.screenshot({path:info.outputPath('routing-final-masked.png'),mask:[page.getByLabel('Phone number',{exact:true}),page.getByLabel('Verification code',{exact:true})],animations:'disabled'}).catch(()=>{});
  await writeFile(info.outputPath('safe-routing-statuses.json'),JSON.stringify(audit,null,2));
  try{await logout(context);}finally{if(granted&&uuid.test(subject))await sql(`DELETE FROM routing.resource_grants WHERE resource_id='${road}' AND issuer='${authority}' AND subject='${subject}'; UPDATE routing.actor_authorities SET approved=false,active=false,epoch=epoch+1 WHERE issuer='${authority}' AND subject='${subject}';`);}
 }
});
