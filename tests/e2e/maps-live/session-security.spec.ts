import {createHash,randomBytes,randomUUID} from 'node:crypto';
import {expect,type BrowserContext} from '@playwright/test';
import {test,fixtureOwner,origin,session,signIn,sql,scalar,authority,uuid,phone,identityFault,loopbackReview,logout} from './fixtures';
import {openLevel} from '../shell';

const reviewPolygon={type:'Polygon',coordinates:[[[77.6,12.974],[77.606,12.974],[77.606,12.98],[77.6,12.98],[77.6,12.974]]]};
const hostCookieSuffix=createHash('sha256').update('/').digest('hex').slice(0,8);

test('original P15-T004 browser refuses cross-origin, fixed-session and logout replay mutations',async({page,context,browser},info)=>{
 if(!process.env.MAPS_LIVE_COMPOSE_PROJECT?.startsWith('maps-review-'))throw Error('Use a fresh owned review stack');
 await fixtureOwner();
 const endpoint=origin+'/api/v1/areas',job=randomUUID();
 const document={name:'Session policy control '+job,geometry:reviewPolygon,attributes:{}};
 const responseCounts=async()=>Number(await scalar('SELECT count(*) FROM spatial.area_records'));
 const before=await responseCounts();
 const subjects:BrowserContext[]=[];
 const observations:Record<string,unknown>={before};
 const cookie=async(ctx:BrowserContext,prefix:string)=>{
  const c=(await ctx.cookies(origin)).find(value=>value.name===prefix+hostCookieSuffix);
  if(!c)throw Error('Expected a host-bound session cookie');
  expect({domain:c.domain,path:c.path,secure:c.secure,httpOnly:c.httpOnly,sameSite:c.sameSite}).toEqual({
   domain:new URL(origin).hostname,path:'/',secure:true,httpOnly:true,sameSite:'Strict'
  });
  return c;
 };
 const attempt=(ctx:BrowserContext,csrf?:string,requestOrigin=origin)=>ctx.request.post(endpoint,{
  data:document,headers:{Origin:requestOrigin,'Idempotency-Key':randomUUID(),...(csrf?{'X-CSRF-Token':csrf}:{})}
 });
 try{
  await page.goto(origin+'/');
  await expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await page.bringToFront();
  const initial=await session(context);
  expect(initial.authenticated).toBe(false);
  const fixedCookie=await cookie(context,'__Host-maps-login-');
  const attacker=await browser.newContext({ignoreHTTPSErrors:loopbackReview});subjects.push(attacker);
  await attacker.addCookies([fixedCookie]);
  await signIn(page);
  const active=await session(context);
  expect(active.authenticated).toBe(true);expect(active.subject).toMatch(uuid);
  const activeCookie=await cookie(context,'__Host-maps-');
  expect((await context.cookies(origin)).some(c=>c.name===fixedCookie.name)).toBe(false);
  expect(active.csrf!==initial.csrf).toBe(true);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${active.subject}','editor',true)`);

  const control=await attempt(context,active.csrf);
  expect(control.status()).toBe(200);
  const {id}=await control.json();
  expect(id).toMatch(uuid);
  expect(await responseCounts()).toBe(before+1);
  expect(Number(await scalar(`SELECT count(*) FROM spatial.area_records WHERE id='${id}'`))).toBe(1);
  const protectedUrl=origin+'/api/v1/areas/'+id;
  expect((await context.request.get(protectedUrl)).status()).toBe(200);
  const csrfRefusals=[];
  for(const proof of [undefined,'bogus-proof',initial.csrf]){
   const result=await attempt(context,proof);
   expect(result.status()).toBe(403);csrfRefusals.push(result.status());
  }
  expect((await session(attacker)).authenticated).toBe(false);
  const fixed=await attempt(attacker,initial.csrf);
  expect(fixed.status()).toBe(401);
  observations.cookies={host_prefix:true,http_only:true,secure:true,same_site:'Strict',path:'/',login_cookie_removed:true,csrf_rotated:true};
  observations.control={status:control.status(),persisted:1};
  observations.csrf_refusals=csrfRefusals;
  observations.fixation={authenticated:false,status:fixed.status()};

  // Use a same-site but cross-origin page so SameSite does not explain the CORS
  // refusal. Only this harness page is intercepted. Requests go to real ingress.
  const own=new URL(origin),hostileOrigin=loopbackReview?'https://localhost:'+(Number(own.port)+1):'https://hostile.maps-review.test';
  const hostile=await context.newPage();
  await hostile.route(hostileOrigin+'/',route=>route.fulfill({contentType:'text/html',body:'<title>Owned hostile origin</title>'}));
  await hostile.goto(hostileOrigin+'/');
  expect(new URL(hostile.url()).origin).toBe(hostileOrigin);
  const browserResult=await hostile.evaluate(async({endpoint,document,csrf,key})=>{
   try{
    await fetch(endpoint,{mode:'cors',credentials:'include',method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf,'Idempotency-Key':key},body:JSON.stringify(document)});
    return 'readable';
   }catch(error){return error instanceof TypeError?'fetch_blocked':'unexpected_error';}
  },{endpoint,document,csrf:active.csrf,key:randomUUID()});
  expect(browserResult).toBe('fetch_blocked');
  const preflight=await context.request.fetch(endpoint,{method:'OPTIONS',headers:{
   Origin:hostileOrigin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type,idempotency-key,x-csrf-token'
  }});
  expect(preflight.status()).toBe(405);
  expect(preflight.headers()['access-control-allow-origin']).toBeUndefined();
  expect(preflight.headers()['access-control-allow-credentials']).toBeUndefined();
  const bypass=await attempt(context,active.csrf,hostileOrigin);
  expect(bypass.status()).toBe(403);
  await hostile.close();
  observations.cors={browser:browserResult,preflight:preflight.status(),allow_origin:null,allow_credentials:null,forced_origin_write:bypass.status()};

  const replay=await browser.newContext({ignoreHTTPSErrors:loopbackReview});subjects.push(replay);
  await replay.addCookies([activeCookie]);
  expect((await replay.request.get(protectedUrl)).status()).toBe(200);
  const loggedOut=await context.request.post(origin+'/api/v1/maps-session/logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':active.csrf}});
  expect(loggedOut.status()).toBe(200);
  const replayedRead=await replay.request.get(protectedUrl);
  // Protected read sends the original credential before the server can clear it.
  expect(replayedRead.status()).toBe(401);
  await replay.addCookies([activeCookie]);
  const replayedWrite=await attempt(replay,active.csrf);
  expect(replayedWrite.status()).toBe(401);
  const after=await responseCounts();
  expect(after).toBe(before+1);
  observations.logout={status:loggedOut.status(),replayed_read:replayedRead.status(),replayed_write:replayedWrite.status(),persisted_after:after};
 }finally{
  for(const subject of subjects)await subject.close();
  await info.attach('session-security-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});

test('original P15-T016 Identity outage fails closed and recovers on the owned stack',async({browser},info)=>{
 test.setTimeout(210000);
 await fixtureOwner();
 const endpoint=origin+'/api/v1/areas',sessionEndpoint=origin+'/api/v1/maps-session/';
 const contexts:BrowserContext[]=[],observations:Record<string,unknown>={};
 const open=async()=>{
  const ctx=await browser.newContext({ignoreHTTPSErrors:loopbackReview});contexts.push(ctx);return ctx;
 };
 const signInActor=async(index:number)=>{
  const ctx=await open(),tab=await ctx.newPage();
  await tab.goto(origin+'/');await expect(tab.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:25000});
  await tab.bringToFront();
  await signIn(tab,'9000'+String((Number(phone.slice(4))+index)%1000000).padStart(6,'0'));
  const current=await session(ctx);
  expect(current.authenticated).toBe(true);expect(current.subject).toMatch(uuid);
  const credential=(await ctx.cookies(origin)).find(c=>c.name==='__Host-maps-'+hostCookieSuffix);
  if(!credential)throw Error('Synthetic issued credential not found');
  await tab.close();return {ctx,current,credential};
 };
 const write=(ctx:BrowserContext,csrf:string,name:string)=>ctx.request.post(endpoint,{
  data:{name,geometry:reviewPolygon,attributes:{}},headers:{Origin:origin,'Idempotency-Key':randomUUID(),'X-CSRF-Token':csrf}
 });
 const count=async()=>Number(await scalar('SELECT count(*) FROM spatial.area_records'));
 let mayBePaused=false;
 try{
  const expired=await signInActor(1);
  const expiry=Date.parse(expired.current.expires_at);
  expect(expiry-Date.now(),'Owned Identity fixture must issue bounded short-lived credentials').toBeGreaterThan(0);
  expect(expiry-Date.now()).toBeLessThan(65000);
  const revoked=await signInActor(2);
  const revoke=await revoked.ctx.request.post(sessionEndpoint+'logout',{data:'',headers:{Origin:origin,'X-CSRF-Token':revoked.current.csrf}});
  expect(revoke.status()).toBe(200);
  await revoked.ctx.addCookies([revoked.credential]);
  await expect.poll(()=>Date.now(),{timeout:65000,intervals:[500,1000]}).toBeGreaterThan(expiry+1000);
  const current=await signInActor(3);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${current.current.subject}','editor',true)`);
  const baseline=await write(current.ctx,current.current.csrf,'Outage healthy control');
  expect(baseline.status()).toBe(200);
  const {id}=await baseline.json();expect(id).toMatch(uuid);
  const protectedURL=endpoint+'/'+id;
  expect((await current.ctx.request.get(protectedURL)).status()).toBe(200);
  const before=await count();
  const newLogin=await open(),loginState=await session(newLogin);
  expect(loginState.authenticated).toBe(false);
  // Maps cannot tell a good pass from a made-up one without Identity, so this shows what every sign-in meets.
  const presentPass=()=>newLogin.request.post(sessionEndpoint+'login',{
   data:{pass:randomBytes(32).toString('base64url')},headers:{Origin:origin,'X-CSRF-Token':loginState.csrf}
  });
  const anonymous=await open(),map=await anonymous.newPage();
  const rendered=async()=>{
   if(!(await map.locator('#features').isVisible()))await map.getByText('Rendered public features',{exact:true}).click();
   const features=JSON.parse(await map.locator('#features').innerText());
   expect(features.roads).toContain('osm:way:1');expect(features.pois).toContain('osm:node:2');
   return features;
  };
  await map.goto(origin+'/owned-overlay-client/index.html');
  await expect(map.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
  await rendered();
  mayBePaused=true;
  expect(await identityFault('pause')).toBe(true);
  const failedRead=await current.ctx.request.get(protectedURL);
  const failedWrite=await write(current.ctx,current.current.csrf,'Outage denied current write');
  expect(failedRead.status()).toBe(503);expect(failedWrite.status()).toBe(503);
  expect((await failedRead.json()).code).toBe('AUTHORITY_UNAVAILABLE');
  const login=await presentPass();
  expect(login.status()).toBe(503);
  const replay:Record<string,{read:number;write:number}>={};
  for(const [name,actor] of Object.entries({expired,revoked})){
   await actor.ctx.addCookies([{...actor.credential,expires:-1}]);
   const read=await actor.ctx.request.get(protectedURL);
   const mutation=await write(actor.ctx,actor.current.csrf,'Outage denied '+name);
   // A genuinely expired Java credential may first hit unavailable upstream.
   expect([401,503]).toContain(read.status());expect([401,503]).toContain(mutation.status());
   replay[name]={read:read.status(),write:mutation.status()};
  }
  await map.reload();
  await expect(map.getByRole('status',{name:'Map status',exact:true})).toHaveText('Public map ready.',{timeout:25000});
  observations.during={current_read:failedRead.status(),current_write:failedWrite.status(),new_login:login.status(),replay,rendered:await rendered(),persisted_before:before,persisted:await count()};
  expect(await count()).toBe(before);
  const resumed=performance.now(),readAttempts:{status:number;elapsed_ms:number}[]=[];
  observations.recovery={read_attempts:readAttempts};
  expect(await identityFault('unpause')).toBe(false);mayBePaused=false;
  // A successful response immediately after unpause didn't prove stability
  // in PR #17. Check independent current decisions without retrying writes.
  let consecutive=0;
  await expect.poll(async()=>{
   await current.ctx.addCookies([{...current.credential,expires:-1}]);
   const read=await current.ctx.request.get(protectedURL);
   readAttempts.push({status:read.status(),elapsed_ms:Math.round(performance.now()-resumed)});
   if(read.status()===200){
    expect((await read.json()).id).toBe(id);
    consecutive++;
   }else{
    expect(read.status()).toBe(503);
    consecutive=0;
   }
   return consecutive;
  },{timeout:19000,intervals:[500,1200,1500]}).toBeGreaterThanOrEqual(3);
  const recovered=await signInActor(5);
  await sql(`INSERT INTO spatial.actor_authorities(issuer,subject,role,approved) VALUES('${authority}','${recovered.current.subject}','editor',true)`);
  const recoveryWrite=await write(recovered.ctx,recovered.current.csrf,'Outage recovered write');
  expect(recoveryWrite.status()).toBe(200);
  const recoveryID=(await recoveryWrite.json()).id;
  expect(recoveryID).toMatch(uuid);
  const readBack=await recovered.ctx.request.get(endpoint+'/'+recoveryID);
  expect(readBack.status()).toBe(200);
  expect((await readBack.json()).id).toBe(recoveryID);
  const denied:Record<string,number>={};
  for(const [name,actor] of Object.entries({expired,revoked})){
   await actor.ctx.addCookies([{...actor.credential,expires:-1}]);
   const replay=await actor.ctx.request.get(protectedURL);
   expect(replay.status()).toBe(401);
   denied[name]=replay.status();
  }
  expect(await count()).toBe(before+1);
  observations.recovery={read_attempts:readAttempts,new_login:true,write:recoveryWrite.status(),read_back:readBack.status(),denied,persisted:await count()};
 }finally{
  if(mayBePaused)await identityFault('unpause');
  for(const context of contexts)await context.close();
  await info.attach('identity-outage-observations',{body:Buffer.from(JSON.stringify(observations,null,2)),contentType:'application/json'});
 }
});

// Needs only IdentityService, the gateway, the edge and the map page, so an owned review stack runs it in every pinned engine.
test('real sign-in and sign-out hold the same cookie, proof and cross-tab boundaries in every engine',async({page,context,browser},info)=>{
 if(!process.env.MAPS_LIVE_COMPOSE_PROJECT?.startsWith('maps-review-'))throw Error('Use a fresh owned review stack');
 test.setTimeout(120000);await fixtureOwner();
 const own='9000'+String((Number(phone.slice(4))+100+['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated'].indexOf(info.project.name))%1000000).padStart(6,'0');
 const endSession=origin+'/api/v1/maps-session/logout',ready=async(tab:typeof page)=>{await openLevel(tab,'account');await expect(tab.getByRole('button',{name:/^Sign (in|out)$/}).first()).toBeVisible({timeout:25000});};
 // The map itself is not asserted: this journey also runs on a review stack without map data.
 await page.goto(origin+'/');await ready(page);await page.bringToFront();
 expect((await session(context)).authenticated).toBe(false);
 await signIn(page,own);
 const active=await session(context);
 expect(active.authenticated).toBe(true);expect(active.subject).toMatch(uuid);
 const credential=(await context.cookies(origin)).find(c=>c.name==='__Host-maps-'+hostCookieSuffix);
 expect({secure:credential?.secure,httpOnly:credential?.httpOnly,sameSite:credential?.sameSite,path:credential?.path}).toEqual({secure:true,httpOnly:true,sameSite:'Strict',path:'/'});
 expect(await page.evaluate(()=>document.cookie)).not.toContain('__Host-maps-');
 const second=await context.newPage();await second.goto(origin+'/');await ready(second);
 await openLevel(second,'account');await expect(second.getByRole('button',{name:'Sign out',exact:true})).toBeVisible();
 const headers=(extra:Record<string,string>)=>({Origin:origin,'Content-Length':'0',...extra});
 for(const [label,sent] of [['no proof',headers({})],['bogus proof',headers({'X-CSRF-Token':'bogus-proof'})],['foreign origin',headers({Origin:'https://attacker.invalid','X-CSRF-Token':active.csrf})]] as const){
  expect((await context.request.post(endSession,{data:'',headers:sent})).status(),label).toBe(403);
 }
 expect((await session(context)).authenticated).toBe(true);
 // A stranger without the cookie learns nothing about the signed-in person.
 const stranger=await browser.newContext({ignoreHTTPSErrors:loopbackReview});
 try{const seen=await session(stranger);expect(seen.authenticated).toBe(false);expect(JSON.stringify(seen)).not.toContain(active.subject);}finally{await stranger.close();}
 await page.bringToFront();await page.getByRole('button',{name:'Sign out',exact:true}).click();
 await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeVisible();
 await second.bringToFront();
 await expect(second.getByRole('button',{name:'Sign in',exact:true})).toBeVisible({timeout:25000});
 expect((await session(context)).authenticated).toBe(false);
 // The ended credential cannot be replayed.
 const replay=await browser.newContext({ignoreHTTPSErrors:loopbackReview});
 try{await replay.addCookies([credential!]);expect((await session(replay)).authenticated).toBe(false);}finally{await replay.close();await logout(context);}
});
