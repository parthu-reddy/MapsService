import {setTimeout as delay} from 'node:timers/promises';
import {randomUUID} from 'node:crypto';
import {test,expect,type BrowserContext} from '@playwright/test';
import {fixtureOwner,origin,phone,authority,uuid,command,signIn,session,sql} from './fixtures';
import {openLevel} from '../shell';

test('original P11-T011 private search and detail reauthorize each native domain',async({page,context,browser},info)=>{
 test.setTimeout(175000);
 const project=process.env.MAPS_LIVE_COMPOSE_PROJECT??'';
 if(!project.startsWith('maps-review-'))throw Error('Owned search review stack required');
 await fixtureOwner();
 const road='71000000-0000-4000-8000-000000000001';
 const name='Joint private search fixture';
 const tabs:BrowserContext[]=[];
 const observations:Record<string,unknown>={};
 async function authenticate(index:number){
  const ctx=await browser.newContext({ignoreHTTPSErrors:false});tabs.push(ctx);
  const number='9000'+String((Number(phone.slice(4))+index)%1000000).padStart(6,'0');
  const view=await session(ctx);
  const opts={headers:{Origin:origin,'X-CSRF-Token':view.csrf}};
  expect((await ctx.request.post(origin+'/api/v1/maps-session/otp',{...opts,data:{phone_number:number}})).status()).toBe(200);
  const otp=await command(['exec',project+'-identity-cache-1','redis-cli','--raw','GET','OTP:'+number+':LOGIN']);
  if(!/^\d{6}$/.test(otp))throw Error('Owned actor verification code unavailable');
  expect((await ctx.request.post(origin+'/api/v1/maps-session/login',{...opts,data:{phone_number:number,otp}})).status()).toBe(200);
  const actor=await session(ctx);
  expect(actor.subject).toMatch(uuid);
  return {ctx,actor};
 }
 async function provision(subject:string,role:'editor'|'viewer'){
  expect(subject).toMatch(uuid);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','${role}',true);
   INSERT INTO routing.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${subject}','${role}',true);
   INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('${road}','${authority}','${subject}',ARRAY[${role==='editor'?"'read','edit'":"'read'"}]);`);
 }
 try{
  await page.goto(origin+'/');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await signIn(page);
  const owner=await session(context);
  await provision(owner.subject,'editor');
  const viewer=await authenticate(1),editor=await authenticate(2),revoked=await authenticate(3);
  await provision(viewer.actor.subject,'viewer');await provision(editor.actor.subject,'editor');await provision(revoked.actor.subject,'viewer');
  const anonymous=await browser.newContext({ignoreHTTPSErrors:false});tabs.push(anonymous);
  const headers=()=>({Origin:origin,'X-CSRF-Token':owner.csrf,'Idempotency-Key':randomUUID()});
  const area=await context.request.post(origin+'/api/v1/areas',{headers:headers(),data:{
   name:name+' area',attributes:{canary:'only-the-area-private-field'},
   geometry:{type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]}
  }});
  expect(area.status()).toBe(200);
  const areaId=(await area.json()).id;
  await openLevel(page,'directions');await page.getByRole('button',{name:'Check routing availability',exact:true}).click();
  await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Choose stops');
  for(const [index,lon] of [[1,'77.65'],[2,'77.655']] as const){
   await page.getByLabel('Stop '+index+' longitude',{exact:true}).fill(lon);
   await page.getByLabel('Stop '+index+' latitude',{exact:true}).fill('12.95');
  }
  await page.getByRole('button',{name:'Calculate directions',exact:true}).click();
  await expect(page.getByLabel('Selected route summary',{exact:true})).toContainText('Route 1');
  await page.getByLabel('New saved route name',{exact:true}).fill(name+' route');
  await page.getByRole('button',{name:'Save selected route',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText(name+' route');
  const routeId=await page.getByLabel('Saved route reference',{exact:true}).inputValue();
  await page.getByLabel('Annotation fields (JSON)',{exact:true}).fill('{"note":"only-the-route-private-field"}');
  await page.getByRole('button',{name:'Add path annotation',exact:true}).click();
  await expect(page.getByLabel('Saved route identity',{exact:true})).toContainText('revision 2');

  const roads=page.getByRole('region',{name:'Road sections',exact:true});
  await openLevel(roads.page(),'studio');await roads.getByRole('button',{name:'Open road selector',exact:true}).click();
  await roads.getByRole('button',{name:'Refresh roads',exact:true}).click();
  await roads.getByLabel('Road catalogue',{exact:true}).selectOption(road);
  await roads.getByRole('button',{name:'Load road',exact:true}).click();
  await roads.getByLabel('Road start percent',{exact:true}).fill('25.1234');
  await roads.getByLabel('Road end percent',{exact:true}).fill('74.8765');
  await roads.getByRole('button',{name:'Add directed interval',exact:true}).click();
  await roads.getByRole('button',{name:'Preview road selection',exact:true}).click();
  await expect(roads.getByRole('button',{name:'Save road section',exact:true})).toBeEnabled();
  await roads.getByRole('button',{name:'Save road section',exact:true}).click();
  await expect(roads.getByRole('status',{name:'Road selection status',exact:true})).toContainText('Saved private road section');
  const sectionId=await roads.getByLabel('Saved section reference',{exact:true}).inputValue();
  if(!uuid.test(sectionId))throw Error('Current saved section missing');
  // Existing parent-read fixture setup. Note permissions below use the
  // normal product mutation separately under the note's owner.
  await sql(`INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES
   ('${sectionId}','${authority}','${viewer.actor.subject}',ARRAY['read']),
   ('${sectionId}','${authority}','${revoked.actor.subject}',ARRAY['read']);`);
  const metadata=roads.getByRole('region',{name:'Metadata editor',exact:true});
  await metadata.getByRole('button',{name:'New metadata record',exact:true}).click();
  await metadata.getByLabel('Metadata attributes JSON',{exact:true}).fill(JSON.stringify({title:name+' note',note:'only-the-note-private-field'}));
  const wrote=page.waitForResponse(r=>new URL(r.url()).pathname==='/api/v1/road-metadata/records'&&r.request().method()==='POST');
  await metadata.getByRole('button',{name:'Save metadata',exact:true}).click();
  await expect(metadata.getByRole('status',{name:'Metadata status',exact:true})).toContainText('Saved metadata revision 1');
  const note=await wrote;expect(note.status()).toBe(200);const document=await note.json();
  const noteId=document.id??document.resource_id??document.record_id;
  const resources=[
   {kind:'area',id:areaId,revision:1,label:name+' area',field:'only-the-area-private-field',path:'areas/'},
   {kind:'saved_route',id:routeId,revision:2,label:name+' route',field:'only-the-route-private-field',path:'saved-routes/'},
   {kind:'metadata',id:noteId,revision:1,label:name+' note',field:'only-the-note-private-field',path:'road-metadata/records/'},
  ];
  for(const resource of resources)expect(resource.id).toMatch(uuid);
  async function permission(who:string,action:'grant'|'revoke'){
   for(const {kind,id,revision} of resources){
    const result=await context.request.post(origin+'/api/v1/resource-grants/'+kind+'/'+id,{
     headers:headers(),data:{action,subject:who,revision,...(action==='grant'?{permissions:['read']}: {})}
    });
    expect(result.status(),kind+" grant transport "+(await result.json()).code).toBe(200);
    expect((await result.json()).event_id).toMatch(uuid);
   }
  }
  await permission(viewer.actor.subject,'grant');await permission(revoked.actor.subject,'grant');
  const matrix:Record<string,unknown>={};
  async function inspect(ctx:BrowserContext,label:string,result:'permit'|'deny'|'anonymous'){
   const cells=[];
   for(const resource of resources){
    for(const query of [resource.label,resource.field,resource.id]){
     // All fixture actors share one proxy address. Stay within its real limit.
     await delay(220);
     const path=origin+'/api/v1/search/resources?kind='+resource.kind+'&limit=1&q='+encodeURIComponent(query);
     const answer=await ctx.request.get(path,{headers:{'If-None-Match':'*'}});
     expect(answer.status()).toBe(result==='anonymous'?401:200);
     const text=await answer.text();
     const found=result==='anonymous'?[]:JSON.parse(text).items;
     expect(found.map((item:{id:string})=>item.id)).toEqual(result==='permit'?[resource.id]:[]);
     expect(text).not.toContain(resource.field);
     if(result!=='permit')expect(text).not.toContain(resource.label);
     if(answer.ok())expect(answer.headers()['cache-control']).toMatch(/private.*no-store/);
     cells.push({kind:resource.kind,status:answer.status(),matched:found.length});
    }
    await delay(220);
    const detail=await ctx.request.get(origin+'/api/v1/'+resource.path+resource.id,{headers:{'If-None-Match':'*'}});
    expect(detail.status()).toBe(result==='permit'?200:result==='anonymous'?401:404);
    expect((await detail.text()).includes(resource.field)).toBe(result==='permit');
   }
   matrix[label]=cells;
  }
  await inspect(context,'owner','permit');await inspect(viewer.ctx,'viewer','permit');
  await inspect(revoked.ctx,'before_revoke','permit');
  const query=origin+'/api/v1/search/resources?limit=1&q='+encodeURIComponent(name);
  let cursor='',terminal=false;
  const seen:string[]=[];
  for(let n=0;n<7;n++){
   const page=await viewer.ctx.request.get(query+(cursor?'&cursor='+encodeURIComponent(cursor):''));
   expect(page.status()).toBe(200);
   const data=await page.json();seen.push(...data.items.map((row:{id:string})=>row.id));
   cursor=data.next_cursor??'';
   if(!cursor){terminal=true;break;}
  }
  expect(terminal).toBe(true);
  expect(seen).toEqual([areaId,...[routeId,noteId].sort()]);
  await permission(revoked.actor.subject,'revoke');
  await inspect(revoked.ctx,'revoked','deny');
  await inspect(editor.ctx,'ungranted_editor','deny');
  await inspect(anonymous,'anonymous','anonymous');
  observations.matrix=matrix;
  observations.continuation={items:seen.length,terminal};
 }finally{
  for(const tab of tabs)await tab.close();
  await info.attach('private-search-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});
