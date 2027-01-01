import {test,beforeEach} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({
 resolve(s,c,next){return next(c.parentURL?.includes('/apps/web/src/')&&/^\.\.?\//.test(s)&&!/\.[a-z]+$/.test(s)?s+'.ts':s,c);},
 load(url,c,next){const r=next(url,c);if(url.includes('/apps/web/src/')&&r.source)r.source=String(r.source).replaceAll('import.meta.env.BASE_URL',"'/'").replaceAll('import.meta.env.VITE_MAPS_AUTH_MODE',"'java'");return r;},
});
const store=new Map(),listeners={};
globalThis.localStorage={getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
globalThis.document={cookie:'',visibilityState:'visible',addEventListener(){},removeEventListener(){}};
globalThis.window={addEventListener(t,f){(listeners[t]??=[]).push(f);},removeEventListener(t,f){listeners[t]=(listeners[t]??[]).filter(v=>v!==f);}};
Object.defineProperty(globalThis,'navigator',{value:{onLine:true},configurable:true});
globalThis.location={origin:'https://maps.test',assign(){}};
const {SessionController}=await import('../../apps/web/src/session-controller.ts');
const FLAG='maps-signout:/',csrf='c'.repeat(43),nonce='l'.repeat(43);
const signedIn=()=>({available:true,authenticated:true,mfa:false,subject:'s',authority:'a',csrf,expires_at:new Date(Date.now()+60000).toISOString()});
const anonymous={available:true,authenticated:false,mfa:false,csrf:nonce};
const json=(status,value)=>new Response(JSON.stringify(value),{status,headers:{'content-type':'application/json'}});
let calls;
// Each entry answers one request; a function may throw to model a network failure.
function server(routes){globalThis.fetch=async(url,options={})=>{const name=String(url).split('/').at(-1);calls.push((options.method??'GET')+' '+name);const answer=routes[name];const value=Array.isArray(answer)?answer.shift():answer;if(value===undefined)throw Error('unexpected request '+name);return typeof value==='function'?value():value;};}
const down=()=>{throw new TypeError('network');};
function live(reasons=[]){const c=new SessionController();c.publish({session:signedIn(),checking:false,message:''});c.register({validate:async()=>{},clear:r=>reasons.push(r)});return c;}
const notify=()=>{for(const f of listeners.storage??[])f({key:FLAG});};
const settle=()=>new Promise(r=>setTimeout(r,10));
beforeEach(()=>{store.clear();document.cookie='';calls=[];listeners.storage=[];});

test('an unconfirmed sign-out stays visible and retryable after a reload',async()=>{
 const first=live();server({'logout':down});await first.logout();
 const unconfirmed=first.getSnapshot().message;assert.match(unconfirmed,/could not be confirmed/);
 const reloaded=new SessionController();server({'logout-status':json(200,{local_invalidated:false,upstream_revoked:false})});await reloaded.refresh();
 assert.equal(reloaded.getSnapshot().message,unconfirmed);assert.equal(reloaded.getSnapshot().session.authenticated,false);
 assert.deepEqual(calls.filter(v=>v.endsWith(' session')),[],'an unconfirmed sign-out must not reopen the session');
 const outage=new SessionController();server({'logout-status':json(503,{})});await outage.refresh();assert.equal(outage.getSnapshot().message,unconfirmed);
 const offline=new SessionController();server({'logout-status':down});await offline.refresh();assert.equal(offline.getSnapshot().message,unconfirmed);
});
test('sign-out status reports only what the server confirmed',async()=>{
 store.set(FLAG,'1');
 const none=new SessionController();server({'logout-status':json(401,{})});await none.refresh();assert.equal(none.getSnapshot().message,'','no relay means nothing to retry');
 const pending=new SessionController();server({'logout-status':json(200,{local_invalidated:true,upstream_revoked:false})});await pending.refresh();assert.match(pending.getSnapshot().message,/pending/);
 const done=new SessionController();server({'logout-status':json(200,{local_invalidated:true,upstream_revoked:true})});await done.refresh();assert.match(done.getSnapshot().message,/^Signed out\./);
});
test('a status poll cannot overwrite the result of a sign-out it raced',async()=>{
 const unconfirmedStatus=()=>json(200,{local_invalidated:false,upstream_revoked:false}),confirmed=()=>json(200,{local_invalidated:true,upstream_revoked:true});
 // Started while the sign-out is in flight.
 const during=live();let finish;const held=new Promise(r=>finish=r);
 server({'logout':()=>held,'logout-status':unconfirmedStatus});
 const out=during.logout();await settle();await during.refresh();assert.doesNotMatch(during.getSnapshot().message,/could not be confirmed/);finish(confirmed());await out;
 assert.match(during.getSnapshot().message,/^Signed out\./);
 // Started before a retried sign-out and answered after it finished.
 store.set(FLAG,'1');const late=new SessionController();late.publish({session:{available:true,authenticated:false,mfa:false,csrf},checking:false});let answer;const status=new Promise(r=>answer=r);
 server({'logout-status':()=>status,'logout':confirmed,'logout-proof':()=>json(200,{csrf})});
 const poll=late.refresh();await settle();await late.logout();assert.match(late.getSnapshot().message,/^Signed out\./);
 answer(unconfirmedStatus());await poll;assert.match(late.getSnapshot().message,/^Signed out\./);
});
test('one brief refusal of the current check hides nothing; a persistent one fails closed',async()=>{
 for(const status of [502,503,504,429]){
  const reasons=[],c=live(reasons);server({session:[json(status,{}),json(200,signedIn())]});await c.refresh();
  assert.deepEqual(reasons,[]);assert.equal(c.getSnapshot().session.authenticated,true);
  const closed=[],d=live(closed);server({session:[json(status,{}),json(status,{})]});await d.refresh();
  assert.deepEqual(closed,['authority_unavailable']);
 }
 const reasons=[],c=live(reasons);server({session:down});await c.refresh();assert.deepEqual(reasons,['authority_unavailable'],'a network failure is not retried');
});
test('only a definite denial of activity closes private work',async()=>{
 // activityAt: pass the 30-second reporting throttle, which also covers process start.
 const report=async(status,reasons)=>{const c=live(reasons);c.activityAt=-1e9;calls.length=0;server({activity:json(status,{})});await c.noteActivity();assert.deepEqual(calls,['POST activity']);return c;};
 for(const status of [503,429,500]){const reasons=[],c=await report(status,reasons);assert.deepEqual(reasons,[]);assert.equal(c.getSnapshot().session.authenticated,true);}
 for(const status of [401,403]){const reasons=[],c=await report(status,reasons);assert.deepEqual(reasons,['authority_unavailable']);assert.equal(c.getSnapshot().session,null);}
});
test('starting and cancelling a sign-in leaves other tabs and shared state alone',async t=>{
 const reasons=[],other=live(reasons);server({session:json(200,signedIn())});t.after(other.start());await settle();reasons.length=0;
 const tab=new SessionController();server({session:json(200,anonymous)});
 assert.equal(await tab.beginSignIn(),nonce);
 assert.equal(store.has(FLAG),false);assert.equal(document.cookie,'');notify();
 assert.deepEqual(reasons,[],'another tab was signed out by a sign-in that revoked nothing');
 calls.length=0;await tab.refresh();assert.deepEqual(calls,[],'polling must not disturb the sign-in form');
 assert.equal(tab.getSnapshot().session.csrf,nonce);
 server({session:json(200,anonymous)});tab.cancelSignIn();await settle();assert.deepEqual(calls,['GET session']);
});
test('a failed sign-in start resumes ordinary checks',async()=>{
 const tab=new SessionController();server({session:[json(503,{}),json(200,anonymous)]});
 await assert.rejects(tab.beginSignIn());await tab.refresh();assert.equal(tab.getSnapshot().session.csrf,nonce);
});
test('starting a sign-in joins a session another tab already completed',async()=>{
 const tab=new SessionController();server({session:json(200,signedIn())});
 assert.equal(await tab.beginSignIn(),null);assert.equal(tab.getSnapshot().session.authenticated,true);assert.equal(tab.getSnapshot().message,'');
});
test('a sign-out in this browser still denies sign-in from joining the old session',async()=>{
 store.set(FLAG,'1');const tab=new SessionController();server({session:json(200,signedIn())});
 await assert.rejects(tab.beginSignIn());
});
test('a login in another tab releases this tab, and the server still decides',async t=>{
 store.set(FLAG,'1');const tab=new SessionController();server({'logout-status':json(401,{})});t.after(tab.start());await settle();
 assert.equal(tab.getSnapshot().session.authenticated,false);
 store.delete(FLAG);calls.length=0;server({session:json(200,signedIn())});notify();await settle();
 assert.deepEqual(calls,['GET session']);assert.equal(tab.getSnapshot().session.authenticated,true);
});
test('a login elsewhere does not release this tab while its own denial cookie remains',async t=>{
 store.set(FLAG,'1');const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode('/'));
 document.cookie='__Host-maps-signout-'+Array.from(new Uint8Array(digest).slice(0,4),v=>v.toString(16).padStart(2,'0')).join('')+'=1';
 const tab=new SessionController();server({'logout-status':json(401,{})});t.after(tab.start());await settle();
 store.delete(FLAG);calls.length=0;server({'logout-status':json(401,{})});notify();await settle();
 assert.deepEqual(calls,['GET logout-status']);assert.equal(tab.getSnapshot().session.authenticated,false);
});
test('an explicit sign-out in another tab still closes this tab',async t=>{
 const reasons=[],c=live(reasons);server({session:json(200,signedIn())});t.after(c.start());await settle();reasons.length=0;
 store.set(FLAG,'1');notify();assert.deepEqual(reasons,['signed_out']);
 calls.length=0;server({'logout-status':json(401,{})});await c.refresh();assert.deepEqual(calls,['GET logout-status'],'a closed tab must not check the session again');
});


test('a page that missed the sign-out of another tab ends with its next check',async()=>{
 const reasons=[],c=live(reasons);store.set(FLAG,'1');server({'logout-status':json(401,{})});await c.refresh();
 assert.deepEqual(reasons,['signed_out']);assert.equal(c.getSnapshot().session.authenticated,false);assert.equal(c.getSnapshot().session.csrf,undefined);
});
test('an answer from before the sign-out does not sign the person in again',async()=>{
 const c=live([]);let answer;server({session:()=>new Promise(done=>{answer=done;})});const old=c.refresh();await settle();
 store.set(FLAG,'1');server({'logout-status':json(401,{})});await c.refresh();assert.equal(c.getSnapshot().session.authenticated,false);
 answer(json(200,signedIn()));await old;assert.equal(c.getSnapshot().session.authenticated,false);
});
test('Maps login sends only coarse device labels and preserves explicit replacement',async()=>{
 const ua='Mozilla/5.0 (Macintosh; Intel Mac OS X 15_0) AppleWebKit/537.36 Chrome/130.0.0.0 Safari/537.36 private-device-canary';
 Object.defineProperty(navigator,'userAgent',{value:ua,configurable:true});
 try {
  const controller=new SessionController();controller.publish({session:anonymous,checking:false});
  const sent=[];
  globalThis.fetch=async(_url,options)=>{sent.push(JSON.parse(options.body));return json(409,{code:'SESSION_LIMIT',sessions:[{id:'11111111-1111-4111-8111-111111111111',device:'Existing',os:'macOS',browser:'Chrome'}]});};
  const input={phone_number:'9000000042',otp:'123456'};
  await controller.signInOperation('login',input);
  assert.deepEqual(sent[0],{...input,device_info:'Maps · Chrome on macOS',os:'macOS',browser:'Chrome'});
  assert.ok(!('replace_session_id' in sent[0]));
  assert.ok(!JSON.stringify(sent[0]).includes(ua));
  const choice='11111111-1111-4111-8111-111111111111';
  await controller.signInOperation('login',{...input,replace_session_id:choice});
  assert.equal(sent[1].replace_session_id,choice);
  assert.equal(sent[1].device_info,'Maps · Chrome on macOS');
 } finally {delete navigator.userAgent;}
});


test('a stale explicit session choice reuses its code once and asks for a fresh choice',async t=>{
 const originalInfo=console.info,logs=[];console.info=value=>logs.push(JSON.parse(value));t.after(()=>{console.info=originalInfo;});
 const input={phone_number:'9000000042',otp:'123456',replace_session_id:'11111111-1111-4111-8111-111111111111'};
 const choices={code:'SESSION_LIMIT',sessions:[{id:'22222222-2222-4222-8222-222222222222',device:'Existing',os:'Linux',browser:'Firefox'}]};
 const controller=new SessionController();controller.publish({session:anonymous,checking:false});
 const sent=[];
 globalThis.fetch=async(url,options)=>{assert.ok(String(url).endsWith('/login'));sent.push(JSON.parse(options.body));return sent.length===1?json(404,{code:'SESSION_CHOICE_UNAVAILABLE'}):json(409,choices);};
 assert.deepEqual(await controller.signInOperation('login',input),choices);
 assert.equal(sent.length,2);assert.equal(sent[0].replace_session_id,input.replace_session_id);
 const {replace_session_id,...withoutChoice}=sent[0];assert.deepEqual(sent[1],withoutChoice);
 assert.equal(logs.length,1);assert.equal(logs[0].error_kind,'stale_choice');assert.equal(logs[0].operation,'sign_in');
 assert.equal(logs[0].stage,'session_choice');assert.match(logs[0].run_id,/^[0-9a-f-]{36}$/);assert.ok(logs[0].elapsed_ms>=0);
 assert.deepEqual(Object.keys(logs[0]).sort(),['operation','stage','run_id','elapsed_ms','error_kind'].sort(),'diagnostics contain no request payload fields');
 assert.ok(!('replace_session_id' in sent[1]));assert.equal(sent[1].otp,input.otp);assert.equal(sent[1].phone_number,input.phone_number);
 assert.equal(input.replace_session_id,'11111111-1111-4111-8111-111111111111','caller choice must not be mutated');
 assert.equal(store.has(FLAG),false);
 for (const [body,code] of [[input,'NOT_FOUND'],[{phone_number:input.phone_number,otp:input.otp},'SESSION_CHOICE_UNAVAILABLE']]) {
  let count=0;globalThis.fetch=async()=>{count++;return json(404,{code});};
  await assert.rejects(controller.signInOperation('login',body));assert.equal(count,1,'unrelated refusals must not retry');
 }
 let count=0;globalThis.fetch=async()=>{count++;return json(404,{code:'SESSION_CHOICE_UNAVAILABLE'});};
 await assert.rejects(controller.signInOperation('login',input));assert.equal(count,2,'only one recovery attempt is allowed');
 let navigated=0;const original=location.assign;
 try {
  location.assign=()=>{navigated++;};let requests=0;
  globalThis.fetch=async()=>++requests===1?json(404,{code:'SESSION_CHOICE_UNAVAILABLE'}):json(200,{signed_in:true});
  assert.equal(await controller.signInOperation('login',input),null);assert.equal(navigated,1);assert.equal(requests,2);
 } finally {location.assign=original;}
});

test('area editor previews require a current Maps CSRF proof and same-origin cookies',async()=>{
 const {editorRequest}=await import('../../apps/web/src/areas/model.ts');
 const body='{"format":"maps-area-v1"}', signal=new AbortController().signal;
 let calls=0;
 globalThis.fetch=async(url,options)=>{
  calls++;
  assert.equal(String(url),'https://maps.test/api/v1/area-editor/import');
  assert.equal(options.credentials,'same-origin');
  assert.equal(options.headers['X-CSRF-Token'],csrf);
  assert.equal(options.body,body);
  return json(200,{document:{name:'Synthetic',attributes:{},geometry:{type:'Polygon',coordinates:[]}},metadata_json:'{"attributes":{}}'});
 };
 await assert.rejects(editorRequest('import',body,signal),/Sign in/);
 assert.equal(calls,0,'an unauthenticated preview must not send a request');
 await editorRequest('import',body,signal,csrf);
 assert.equal(calls,1);
});
test('an expiry notice survives later anonymous polls and a different account discards earlier work',async()=>{
 const reasons=[],c=live(reasons);
 server({session:[json(200,signedIn()),json(200,anonymous),json(200,anonymous)]});
 await c.refresh();assert.deepEqual(reasons,[]);
 await c.refresh();const notice=c.getSnapshot().message;assert.match(notice,/Unsaved area drafts stay only in this tab for the same account/);assert.deepEqual(reasons,['authority_changed']);
 await c.refresh();assert.equal(c.getSnapshot().message,notice,'the next anonymous poll must keep the expiry notice');
 // The same account returning keeps same-account work; another account discards it.
 server({session:[json(200,signedIn()),json(200,{...signedIn(),subject:'other'})]});
 await c.refresh();assert.deepEqual(reasons,['authority_changed']);assert.equal(c.getSnapshot().message,'');
 await c.refresh();assert.deepEqual(reasons,['authority_changed','account_changed']);
 // A tab that never held an account has nothing to explain.
 const fresh=new SessionController();server({session:json(200,anonymous)});await fresh.refresh();assert.equal(fresh.getSnapshot().message,'');
});
test('joining a sign-in completed in another tab discards work from the earlier account',async()=>{
 const c=new SessionController(),reasons=[];
 c.register({validate:async()=>{},clear:reason=>reasons.push(reason)});
 server({session:[json(200,signedIn()),json(200,anonymous),json(200,{...signedIn(),subject:'other'})]});
 await c.refresh();
 await c.refresh();
 assert.equal(await c.beginSignIn(),null);
 assert.equal(c.getSnapshot().session.subject,'other');
 assert.deepEqual(reasons,['authority_changed','authority_changed','account_changed']);
});
// Firefox and WebKit cut a page's requests a few milliseconds after beforeunload, while its handlers still run.
const storage=()=>{const held=new Map();globalThis.sessionStorage={getItem:k=>held.get(k)??null,setItem:(k,v)=>held.set(k,v),removeItem:k=>held.delete(k)};};
const fire=(type,event={})=>{for(const f of [...listeners[type]??[]])f(event);};
const ID='c5e72fad-ae29-878c-a8bd-93949125dd99';
async function open(){
 storage();globalThis.location={origin:'https://maps.test',pathname:'/',search:'',assign(){}};globalThis.document.addEventListener=()=>{};
 const view=await import('../../apps/web/src/map/view-state.ts'),reasons=[],c=new SessionController();
 c.register({validate:async()=>{},clear:r=>{reasons.push(r);if(r!=='inactive')view.rememberPrivateReference('area',null);}});
 server({session:()=>json(200,signedIn())});const stop=c.start();await settle();assert.equal(c.getSnapshot().session?.authenticated,true);view.rememberPrivateReference('area',ID);reasons.length=0;
 return {c,view,reasons,stop,kept:()=>view.readPrivateReference('area')===ID};
}
test('a reload during the access check hides private content but keeps the selection to restore',async()=>{
 const p=await open();
 try{
  let cut;server({session:()=>new Promise((_,no)=>cut=()=>no(new TypeError('NetworkError')))});
  const check=p.c.refresh();await settle();fire('beforeunload');cut();await check;
  assert.deepEqual(p.reasons,['inactive'],'private content is still cleared');assert.equal(p.kept(),true);
  assert.equal(p.c.getSnapshot().session,null);
 }finally{p.stop();}
});
test('a reload during a private read keeps the selection too',async()=>{
 const p=await open();
 try{const read=p.c.privateRead(async()=>{fire('beforeunload');throw new TypeError('NetworkError');});await assert.rejects(read);
  assert.deepEqual(p.reasons,['inactive']);assert.equal(p.kept(),true);
  p.view.dropUnavailableReference('area');assert.equal(p.kept(),true,'an interrupted restore keeps it');
 }finally{p.stop();}
});
test('without a reload, lost access still forgets the selection',async()=>{
 const p=await open();
 try{server({session:down});await p.c.refresh();assert.deepEqual(p.reasons,['authority_unavailable']);assert.equal(p.kept(),false);
  p.view.rememberPrivateReference('area',ID);p.view.dropUnavailableReference('area');assert.equal(p.kept(),false);
 }finally{p.stop();}
});
test('a page that stayed after all is strict again',async()=>{
 for(const sign of [()=>fire('pageshow'),()=>fire('pointerdown',{isTrusted:true}),()=>fire('keydown',{isTrusted:true})]){
  const p=await open();
  try{fire('beforeunload');sign();await settle();p.reasons.length=0;server({session:down});await p.c.refresh();
   assert.deepEqual(p.reasons,['authority_unavailable']);assert.equal(p.kept(),false);
  }finally{p.stop();}
 }
 const p=await open();
 try{fire('beforeunload');fire('pointerdown',{isTrusted:false});server({session:down});await p.c.refresh();assert.deepEqual(p.reasons,['inactive'],'a scripted click proves nothing');}finally{p.stop();}
});
test('a definite answer forgets the selection even while the page is leaving',async()=>{
 const other=await open();
 try{fire('beforeunload');server({session:json(200,{...signedIn(),subject:'other'})});await other.c.refresh();assert.deepEqual(other.reasons,['account_changed']);assert.equal(other.kept(),false);}finally{other.stop();}
 const ended=await open();
 try{fire('beforeunload');server({session:json(200,anonymous)});await ended.c.refresh();assert.deepEqual(ended.reasons,['authority_changed']);assert.equal(ended.kept(),false);}finally{ended.stop();}
 const out=await open();
 try{fire('beforeunload');server({logout:down});await out.c.logout();assert.deepEqual(out.reasons,['signed_out']);assert.equal(out.kept(),false);}finally{out.stop();}
});

const {kept,keptStops}=await import('../../apps/web/src/places/forget.ts');
const {addStop,dragged,emptyStops,setStop,swapStops,typeStop}=await import('../../apps/web/src/directions/stops.ts');
const {droppedPin}=await import('../../apps/web/src/map/gestures.ts');
const HOME={label:'Secret home',id:'coordinate',point:[77.6,12.9],saved:true},CAFE={label:'Cafe',id:'osm:node:5',release:'r',point:[77.7,12.8]};
/** What Levels and DirectionsLevel hold, cleared by the same functions under a real controller. */
function screen(c){
 const s={stops:setStop(setStop(addStop(emptyStops()),0,CAFE),2,HOME),card:{id:'osm:node:9',saved:true},pin:droppedPin(77.6,12.9,1,true)};
 c.register({validate:async()=>{},clear:r=>{s.stops=keptStops(r,s.stops);s.card=kept(r,s.card);s.pin=kept(r,s.pin);}});
 return s;
}
const leaves={
 'signing out':async c=>{server({'logout':json(200,{local_invalidated:true,upstream_revoked:true})});await c.logout();},
 'a session that ended elsewhere':async c=>{server({session:json(200,anonymous)});await c.refresh();},
 'another account':async c=>{server({session:json(200,{...signedIn(),subject:'other'})});await c.refresh();},
};
for(const [name,leave] of Object.entries(leaves))test(name+' takes a saved place out of the directions, the place card and the pin; a searched place stays',async()=>{
 const c=live();server({session:json(200,signedIn())});await c.refresh();
 const saved=screen(c),searched=screen(c);
 searched.stops=setStop(searched.stops,2,CAFE);searched.card={id:'osm:node:5',saved:false};searched.pin=droppedPin(77.7,12.8,2);
 const before={...searched};
 await leave(c);
 assert.deepEqual(saved.stops.map(r=>[r.endpoint,r.text]),[[CAFE,'Cafe'],[null,''],[null,'']]);
 assert.equal(saved.card,null);assert.equal(saved.pin,null);assert.doesNotMatch(JSON.stringify(saved),/Secret|77\.6/);
 assert.deepEqual(searched,before);
});
test('a saved stop is known after a swap or a drag, and what is left of its typed name goes too',()=>{
 const rows=setStop(setStop(emptyStops(),0,CAFE),1,HOME);
 assert.deepEqual(keptStops('signed_out',swapStops(rows)).map(r=>r.text),['','Cafe']);
 assert.equal(kept('signed_out',dragged([77.61,12.91],HOME)),null);assert.ok(kept('signed_out',dragged([77.61,12.91],CAFE)));
 assert.equal(keptStops('signed_out',typeStop(rows,1,'Secret hom'))[1].text,'');
});
test('a tab that is only hidden, offline or unverified keeps the way home',()=>{
 const rows=setStop(emptyStops(),1,HOME);
 for(const reason of ['inactive','offline','authority_unavailable']){assert.equal(keptStops(reason,rows),rows);assert.equal(kept(reason,HOME),HOME);}
});
