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
const anonymous={available:true,authenticated:false,mfa:false,csrf:nonce,challenge:'h'.repeat(43)};
const json=(status,value)=>new Response(JSON.stringify(value),{status,headers:{'content-type':'application/json'}});
let calls;
// Each entry answers one request; a function may throw to model a network failure.
function server(routes){globalThis.fetch=async(url,options={})=>{const name=String(url).split('/').at(-1);calls.push((options.method??'GET')+' '+name);const answer=routes[name];const value=Array.isArray(answer)?answer.shift():answer;if(value===undefined)throw Error('unexpected request '+name);return typeof value==='function'?value():value;};}
const nobody=()=>json(200,{success:true,data:{signedIn:false}});
const down=()=>{throw new TypeError('network');};
function live(reasons=[]){const c=new SessionController();c.publish({session:signedIn(),checking:false,message:''});c.register({validate:async()=>{},clear:r=>reasons.push(r)});return c;}
const notify=()=>{for(const f of listeners.storage??[])f({key:FLAG});};
const settle=()=>new Promise(r=>setTimeout(r,10));
// The page asks the app only after the map was drawn.
const drawn=c=>{c.drawn=true;return c;};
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
 const none=drawn(new SessionController());server({'logout-status':json(401,{}),session:json(200,anonymous),'maps-pass':nobody});await none.refresh();assert.match(none.getSnapshot().message,/^Signed out\./,'nobody is signed in to the app, so nothing is left to sign out');
 store.set(FLAG,'1');
 const pending=new SessionController();server({'logout-status':json(200,{local_invalidated:true,upstream_revoked:false})});await pending.refresh();assert.match(pending.getSnapshot().message,/pending/);assert.equal(store.has(FLAG),true);
 const done=new SessionController();server({'logout-status':json(200,{local_invalidated:true,upstream_revoked:true})});await done.refresh();assert.match(done.getSnapshot().message,/^Signed out\./);assert.equal(store.has(FLAG),false,'a confirmed sign-out needs no mark');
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
 const reasons=[],c=drawn(live(reasons));
 server({session:[json(200,signedIn()),json(200,anonymous),json(200,anonymous)],'maps-pass':nobody});
 await c.refresh();assert.deepEqual(reasons,[]);
 reasons.length=0;await c.refresh();const notice=c.getSnapshot().message;assert.match(notice,/Unsaved area drafts stay only in this tab for the same account/);assert.deepEqual(reasons,['authority_unavailable','authority_changed'],'hidden first, and let go only when the app says nobody');reasons.shift();
 await c.refresh();assert.equal(c.getSnapshot().message,notice,'the next anonymous poll must keep the expiry notice');
 // The same account returning keeps same-account work; another account discards it.
 server({session:[json(200,signedIn()),json(200,{...signedIn(),subject:'other'})]});
 await c.refresh();assert.deepEqual(reasons,['authority_changed']);assert.equal(c.getSnapshot().message,'');
 await c.refresh();assert.deepEqual(reasons,['authority_changed','account_changed']);
 // A tab that never held an account has nothing to explain.
 const fresh=new SessionController();server({session:json(200,anonymous)});await fresh.refresh();assert.equal(fresh.getSnapshot().message,'');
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
 try{fire('beforeunload');drawn(ended.c);server({session:json(200,anonymous),'maps-pass':nobody});await ended.c.refresh();assert.deepEqual(ended.reasons,['authority_unavailable','authority_changed']);assert.equal(ended.kept(),false);}finally{ended.stop();}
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
 'a session that ended elsewhere':async c=>{drawn(c);server({session:json(200,anonymous),'maps-pass':nobody});await c.refresh();},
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
