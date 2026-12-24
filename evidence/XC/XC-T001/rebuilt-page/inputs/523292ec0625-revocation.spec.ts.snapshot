import {randomUUID} from 'node:crypto';
import {test,expect,type BrowserContext,type Page} from '@playwright/test';
import {PNG} from 'pngjs';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {fixtureOwner,origin,phone,authority,uuid,session,signIn,sql,scalar,command,loopbackReview} from './fixtures';
import {MAP_ONLY,openLevel} from '../shell';

const visibleArea='Owned warm private overlay';
const hostileTitle=visibleArea+' ಕನ್ನಡ <img src=/maps-popup-execution-canary onerror=window.mapsPopupExecuted=1>';
const geometry={type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]};
const mapStatus=(page:Page)=>page.getByRole('status',{name:'Map status',exact:true});
async function privatePixels(page:Page){
 const png=PNG.sync.read(await page.locator('.map-canvas canvas').screenshot({animations:'disabled',style:MAP_ONLY}));
 let count=0;
 for(let offset=0;offset<png.data.length;offset+=4){
  const [red,green,blue]=png.data.subarray(offset,offset+3);
  if(red>145&&red<215&&green<75&&blue>65&&blue<150)count++;
 }
 return count;
}

test('original XC-T001 revokes the warmed private overlay across two replicas',async({page,context,browser},info)=>{
 test.setTimeout(150000);
 const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'';
 if(!project.startsWith('maps-review-'))throw Error('Owned review replicas required');
 await fixtureOwner();
 const replicas=['edge','edge-b'];
 for(const service of replicas){
  expect(await command(['inspect','--format','{{index .Config.Labels "com.docker.compose.project"}}',project+'-'+service+'-1'])).toBe(project);
 }
 const peers:BrowserContext[]=[];
 const observations:Record<string,unknown>={};
 async function authenticated(tab:Page,ctx:BrowserContext,index:number,role:'viewer'|'editor'){
  await tab.goto(origin+'/');
  await expect(mapStatus(tab)).toHaveText('Streets map ready.',{timeout:25000});
  await tab.bringToFront();
  await signIn(tab,'9000'+String((Number(phone.slice(4))+index)%1000000).padStart(6,'0'));
  const actor=await session(ctx);
  expect(actor.subject).toMatch(uuid);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${actor.subject}','${role}',true)`);
  return actor;
 }
 async function peer(){
  const ctx=await browser.newContext({ignoreHTTPSErrors:loopbackReview});peers.push(ctx);return ctx;
 }
 try{
  const owner=await peer(),ownerPage=await owner.newPage(),ownerActor=await authenticated(ownerPage,owner,11,'editor');
  const editorA=await authenticated(page,context,12,'editor');
  const other=await peer(),otherPage=await other.newPage();
  const editorB=await authenticated(otherPage,other,13,'editor');
  expect(new Set([ownerActor.subject,editorA.subject,editorB.subject]).size).toBe(3);
  await ownerPage.close();await otherPage.close();await page.bringToFront();
  const created=await owner.request.post(origin+'/api/v1/areas',{data:{name:hostileTitle,geometry,attributes:{review_canary:'fixture-private-export'}},headers:{
   Origin:origin,'Idempotency-Key':randomUUID(),'X-CSRF-Token':ownerActor.csrf
  }});
  expect(created.status()).toBe(200);
  const {id,revision}=await created.json();
  expect(id).toMatch(uuid);expect(revision).toBe(1);
  const permissionPath=origin+'/api/v1/resource-grants/area/'+id;
  const grantChange=(action:'grant'|'revoke')=>owner.request.post(permissionPath,{
   data:{action,subject:editorA.subject,revision,...(action==='grant'?{permissions:['read','export']}: {})},
   headers:{Origin:origin,'Idempotency-Key':randomUUID(),'X-CSRF-Token':ownerActor.csrf}
  });
  const granted=await grantChange('grant');
  expect(granted.status()).toBe(200);
  const grant=await granted.json();
  expect(grant.event_id).toMatch(uuid);
  const paths={tile:'/tiles/14/11723/7596.mvt',document:'',export:'/export'};
  const observedRequests:{replica:string;request_id:string;representation:string;status:number;phase:string}[]=[];
  async function read(ctx:BrowserContext,replica:string,representation:string,suffix:string,phase:string){
   const response=await ctx.request.get(origin+'/api/v1/resources/'+id+suffix,{
    headers:{'X-Maps-Review-Replica':replica,...(phase==='warm'?{}:{'If-None-Match':'*'})}
   });
   expect(response.headers()['x-maps-review-replica']).toBe(replica);
   expect(response.headers()['cache-control']).toMatch(/private.*no-store/);
   const requestID=response.headers()['x-request-id'];
   expect(requestID).toMatch(/^[a-f0-9-]{32,36}$/);
   observedRequests.push({replica,request_id:requestID,representation,status:response.status(),phase});
   return response;
  }
  const warmStreams=new Map<string,Buffer>();
  for(const replica of replicas)for(const [kind,suffix] of Object.entries(paths)){
   const result=await read(context,replica,kind,suffix,'warm');
   expect(result.status()).toBe(200);
   const body=await result.body();
   expect(body.length).toBeGreaterThan(0);
   if(kind==='tile'){
    const layer=new VectorTile(new PbfReader(body)).layers.areas;
    expect(layer?.length).toBe(1);
    expect(layer.feature(0).properties.id).toBe(id);
    expect(layer.feature(0).properties.revision).toBe(revision);
   }else expect(body.toString()).toContain('fixture-private-export');
   const prior=warmStreams.get(kind);
   if(prior)expect(body.equals(prior)).toBe(true);
   else warmStreams.set(kind,body);
  }
  const box=page.getByRole('switch',{name:/My areas/}),area=page.getByRole('button',{name:/Owned warm private overlay/});
  expect(await privatePixels(page)).toBe(0);
  await openLevel(page,'layers');await box.check();
  await expect(area).toBeVisible();
  await expect.poll(()=>privatePixels(page)).toBeGreaterThan(10);
  const before=await privatePixels(page);
  const attemptedLoads:string[]=[];
  page.on('request',request=>{
   if(new URL(request.url()).pathname==='/maps-popup-execution-canary')attemptedLoads.push(request.url());
  });
  await area.click();
  const popup=page.locator('.private-area-popup');
  await expect(popup).toBeVisible();
  await expect(popup).toContainText(hostileTitle);
  await expect(popup.locator('img, script, a')).toHaveCount(0);
  expect(await page.evaluate(()=>Reflect.has(window,'mapsPopupExecuted'))).toBe(false);
  expect(attemptedLoads).toEqual([]);

  const start=performance.now();
  const revoked=await grantChange('revoke');
  expect(revoked.status()).toBe(200);
  const record=await revoked.json();
  expect(record.epoch).toBe(grant.epoch+1);
  const refreshBoundMs=8000;
  await expect(area).toHaveCount(0,{timeout:refreshBoundMs});
  await expect(popup).toHaveCount(0,{timeout:refreshBoundMs});
  await expect.poll(()=>privatePixels(page),{timeout:refreshBoundMs}).toBe(0);
  const clearedMs=Math.round(performance.now()-start);
  expect(clearedMs).toBeLessThanOrEqual(refreshBoundMs);
  await expect(mapStatus(page)).toHaveText('Streets map ready.');
  expect((await scalar(`SELECT operation||':'||revision||':'||epoch FROM spatial.permission_events WHERE id='${record.event_id}'`))).toBe('revoke:1:'+record.epoch);

  for(const replica of replicas)for(const [kind,suffix] of Object.entries(paths)){
   for(const [who,ctx] of [['revoked',context],['ungranted',other]] as const){
    const result=await read(ctx,replica,kind,suffix,who);
    expect(result.status()).toBe(404);
    const body=await result.text();
    expect(body).not.toContain(id);expect(body).not.toContain('fixture-private-export');
   }
   expect((await read(owner,replica,kind,suffix,'owner-control')).status()).toBe(200);
  }
  for(const replica of replicas){
   const logs=await command(['logs','--tail','100',project+'-'+replica+'-1'],true);
   for(const request of observedRequests.filter(row=>row.replica===replica))expect(logs.includes(request.request_id)).toBe(true);
  }
  const publicPage=await other.newPage();
  await publicPage.goto(origin+'/owned-overlay-client/index.html');
  await expect(mapStatus(publicPage)).toHaveText('Public map ready.',{timeout:25000});
  await publicPage.getByText('Rendered public features',{exact:true}).click();
  const features=JSON.parse(await publicPage.locator('#features').innerText());
  expect(features.roads).toContain('osm:way:1');expect(features.pois).toContain('osm:node:2');
  observations.renderer={before_pixels:before,after_pixels:0,clear_ms:clearedMs,bound_ms:refreshBoundMs,public_features:features,popup_kept_literal:true,popup_removed:true,popup_fetches:attemptedLoads.length};
  observations.revoke={revision,epoch_before:grant.epoch,epoch_after:record.epoch};
  observations.requests=observedRequests;
 }finally{
  for(const peer of peers)await peer.close();
  await info.attach('two-replica-revocation-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});
