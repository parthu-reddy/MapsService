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
globalThis.location={assign(){}};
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
 for(const status of [503,429]){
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
