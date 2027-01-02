// One sign-in for the app and Maps, as the page does it. Both servers are modelled: the app knows who is signed in there,
// Maps has a record per browser, and a pass works once and for one challenge. The numbers are the plan's scenarios.
import {test,beforeEach,afterEach} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({
 resolve(s,c,next){return next(c.parentURL?.includes('/apps/web/src/')&&/^\.\.?\//.test(s)&&!/\.[a-z]+$/.test(s)?s+'.ts':s,c);},
 load(url,c,next){const r=next(url,c);if(url.includes('/apps/web/src/')&&r.source)r.source=String(r.source).replaceAll('import.meta.env.BASE_URL',"'/'").replaceAll('import.meta.env.VITE_MAPS_AUTH_MODE',"'java'");return r;},
});
const storage=held=>({getItem:k=>held.get(k)??null,setItem:(k,v)=>held.set(k,String(v)),removeItem:k=>held.delete(k)});
const shared=new Map(),kept=new Map(),cookies=new Map();
globalThis.localStorage=storage(shared);globalThis.sessionStorage=storage(kept);
const hooks=target=>({on:{},addEventListener(t,f){(this.on[t]??=new Set()).add(f);},removeEventListener(t,f){this.on[t]?.delete(f);},fire(t,e={}){for(const f of [...this.on[t]??[]])f(e);}});
globalThis.window=hooks();
globalThis.document={...hooks(),visibilityState:'visible',get cookie(){return [...cookies].map(([k,v])=>k+'='+v).join('; ');},set cookie(line){const [pair,...rest]=line.split('; '),at=pair.indexOf('=');if(rest.includes('Max-Age=0'))cookies.delete(pair.slice(0,at));else cookies.set(pair.slice(0,at),pair.slice(at+1));}};
Object.defineProperty(globalThis,'navigator',{value:{onLine:true},configurable:true});
let went=[];globalThis.location={origin:'https://maps.test',pathname:'/',search:'',assign:to=>went.push(to)};
const {SessionController,RENEW_MS,QUIET_MS,QUIET_AGAIN_MS}=await import('../../apps/web/src/session-controller.ts');
const {signedOutMeanwhile}=await import('../../apps/web/src/auth-lifecycle.ts');
const MARK='maps-signout:/',text=(letter,n=43)=>letter.repeat(n),ref=session=>session.padEnd(43,'r');
// Every answer tells the server's time, which `maps.ahead` moves away from this computer's.
const json=(status,value)=>new Response(JSON.stringify(value),{status,headers:{'content-type':'application/json',date:new Date(Date.now()+maps.ahead).toUTCString()}});

/** As the app wraps every answer (ApiResponse); SignInCookieHttpTest in IdentityService holds it to this shape. */
const answer=data=>({success:true,message:'',data,timestamp:'2027-01-02T00:00:00Z'});
let calls,app,maps,pages,clock,logs;
const realNow=performance.now.bind(performance),realInfo=console.info;
/** What both servers do with one request of this browser. */
function serve(url,options){
 const name=url.split('/').at(-1),body=options.body?JSON.parse(options.body):{},mark=[...cookies].find(([k])=>k.startsWith('__Host-maps-signout-'))?.[1]??'';
 if(name==='maps-pass'){
  assert.equal(url,'https://labouffe.in/api/v1/auth/maps-pass');assert.equal(options.credentials,'include');assert.deepEqual(Object.keys(body),['challenge']);
  if(app.down)throw new TypeError('network');
  if(!app.session)return json(200,answer({signedIn:false}));
  const pass=text('p',42)+(app.passes.length%10);app.passes.push({pass,challenge:body.challenge,session:app.session,person:app.person});return json(200,answer({signedIn:true,pass}));
 }
 assert.ok(url.startsWith('/api/v1/maps-session/'),url);assert.equal(options.credentials,'same-origin');
 // `record` is what the session cookie names, `left` what the cookie of a sign-out names. Both rules are those of java_relay.go.
 if(maps.record&&maps.record.expires<=Date.now()+maps.ahead)maps.record=null;
 const end=()=>{app.ended.push(maps.left.session);if(app.session===maps.left.session)app.session=null;maps.left.revoked=true;};
 const meant=[maps.record,maps.left].find(r=>r&&(mark.length!==43||mark===ref(r.session)));
 if(name==='session'){
  if(maps.record&&!mark)return json(200,{available:true,authenticated:true,mfa:false,authority:'a',subject:maps.record.person,csrf:text('c'),sign_out_ref:ref(maps.record.session),expires_at:new Date(maps.record.expires).toISOString()});
  maps.challenge??=text('h',42)+maps.challenges++%10;return json(200,{available:true,authenticated:false,mfa:false,authority:'a',csrf:text('v'),challenge:maps.challenge});
 }
 if(name==='login'){
  const at=app.passes.findIndex(p=>p.pass===body.pass&&p.challenge===maps.challenge);if(at<0)return json(403,{});
  const [pass]=app.passes.splice(at,1);
  if(maps.left&&!maps.left.revoked&&maps.left.session===pass.session)return json(409,{code:'SIGN_OUT_PENDING'});
  if(mark===ref(pass.session)){maps.record=null;maps.left={...pass,revoked:false};if(!app.logoutDown)end();return json(409,{code:app.logoutDown?'SIGN_OUT_PENDING':'SIGNED_OUT'});}
  maps.record={...pass,expires:Date.now()+maps.ahead+15*60000};maps.left=null;maps.challenge=null;cookies.clear();if(maps.keepsNoCookie)maps.record=null;return json(200,{signed_in:true});
 }
 if(maps.down)throw new TypeError('network');
 if(name==='refresh'){if(!maps.record||mark)return json(401,{});assert.equal(options.headers['X-CSRF-Token'],text('c'));if(maps.refuses)return json(503,{});maps.record.expires=Date.now()+maps.ahead+15*60000;return json(200,{refreshed:true});}
 if(!meant)return json(401,{});
 if(name==='logout-status')return json(200,{local_invalidated:meant===maps.left,upstream_revoked:!!meant.revoked});
 if(name==='logout-proof')return json(200,{csrf:text('c')});
 assert.equal(options.headers['X-CSRF-Token'],text('c'));
 if(name==='logout'&&maps.refuses)return json(503,{});
 if(name==='logout'){if(meant!==maps.left){maps.left={...meant,revoked:false};maps.record=null;}if(!app.logoutDown&&!maps.left.revoked)end();return json(200,{local_invalidated:true,upstream_revoked:!app.logoutDown});}
 throw Error('unexpected '+name);
}
/** Until the page has no request open and starts no other: a time would be too short on a busy computer. */
let running=0;
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function settle(){for(let quiet=0;quiet<4;quiet=running?0:quiet+1)await pause(1);}
const asked=()=>calls.filter(v=>v==='maps-pass').length;
const signInToApp=(person='anna',session='s1')=>{app.person=person;app.session=session;};
/** Opens the page in a tab and lets it draw its map. */
async function open({draw=true}={}){
 const c=new SessionController(),reasons=[],said=[];c.subscribe(()=>{const {message}=c.getSnapshot();if(message&&said.at(-1)!==message)said.push(message);});
 c.register({validate:async()=>{},clear:r=>reasons.push(r)});
 const stop=c.start();pages.push(stop);await settle();if(draw){c.mapDrawn();await settle();}
 return {c,reasons,said,stop:()=>{stop();pages.splice(pages.indexOf(stop),1);},get who(){return c.getSnapshot().session?.authenticated?c.getSnapshot().session.subject:null;},get message(){return c.getSnapshot().message;}};
}
const look=async away=>{document.visibilityState='hidden';document.fire('visibilitychange');away?.();document.visibilityState='visible';document.fire('visibilitychange');await settle();};
const later=ms=>{clock+=ms;};
beforeEach(()=>{
 running=0; shared.clear();kept.clear();cookies.clear();calls=[];went=[];logs=[];pages=[];clock=0;document.visibilityState='visible';navigator.onLine=true;
 app={session:null,person:null,passes:[],ended:[],down:false,logoutDown:false};maps={record:null,left:null,challenge:null,challenges:0,down:false,refuses:false,keepsNoCookie:false,ahead:0};
 performance.now=()=>realNow()+clock+1e6;console.info=line=>logs.push(line);
 globalThis.fetch=async(url,options={})=>{url=String(url);calls.push(url.split('/').at(-1));running++;try{await pause(1);options.signal?.throwIfAborted();return serve(url,options);}finally{running--;}};
});
afterEach(()=>{for(const stop of [...pages])stop();performance.now=realNow;console.info=realInfo;});

test('S-047 somebody who is signed in to the app is signed in on Maps without a press, and asked about once',async()=>{
 signInToApp();const page=await open();
 assert.equal(page.who,'anna');assert.deepEqual(page.said,[],'nothing is said about it');assert.equal(asked(),1);
 for(let i=0;i<4;i++){later(QUIET_MS);await page.c.refresh();}
 assert.equal(asked(),1);assert.deepEqual(went,[]);
 const line=JSON.parse(logs[0]);assert.equal(line.outcome,'signed_in');assert.doesNotMatch(logs.join(),/anna|s1|ppp|hhh|ccc/,'the log names nobody');
});
test('S-048 a visitor sees the map first: the question waits for it, is silent, and is not repeated by the checks',async()=>{
 const page=await open({draw:false});assert.deepEqual(calls,['session']);assert.equal(page.c.getSnapshot().session.available,true);
 page.c.mapDrawn();await settle();assert.equal(asked(),1);assert.deepEqual(page.said,[]);assert.deepEqual(page.reasons,[]);assert.equal(page.c.getSnapshot().checking,false);
 for(let i=0;i<5;i++){later(QUIET_AGAIN_MS);await page.c.refresh();}
 assert.equal(asked(),1);
 // Looking at the tab again asks anew, but never in quick succession.
 await look();await look();assert.equal(asked(),2);
});
test('S-049 the app does not answer: a visitor notices nothing and can still press "Sign in"',async()=>{
 app.down=true;const page=await open();
 assert.equal(asked(),1);assert.deepEqual(page.said,[]);assert.equal(page.c.getSnapshot().session.available,true);assert.equal(page.c.getSnapshot().checking,false);
 await page.c.signIn();assert.deepEqual(went,['https://labouffe.in/login?for=maps']);
 assert.equal(JSON.parse(logs[0]).error_kind,'network');
});
test('S-049 a slow app is given up after three seconds and holds nothing up',async t=>{
 t.mock.timers.enable({apis:['setTimeout']});
 const page=new SessionController();pages.push(()=>{});page.drawn=true;
 const answer=globalThis.fetch;globalThis.fetch=(url,options)=>String(url).endsWith('maps-pass')?new Promise((_,no)=>options.signal.addEventListener('abort',()=>no(options.signal.reason))):Promise.resolve(serve(String(url),options));
 const check=page.refresh();for(let i=0;i<20;i++)await Promise.resolve();await new Promise(r=>setImmediate(r));
 assert.equal(page.getSnapshot().session.available,true,'the visitor has the page meanwhile');
 t.mock.timers.tick(3000);await check;globalThis.fetch=answer;
 assert.equal(JSON.parse(logs[0]).error_kind,'stopped');assert.equal(page.getSnapshot().message,'');
});
test('S-050 back from the sign-in page the person is signed in, and what waits in the tab is untouched',async()=>{
 kept.set('maps.services.v1:/','{"waits":true}');const before=await open();
 await before.c.signIn();before.stop();signInToApp();later(QUIET_MS);
 const after=await open();assert.equal(after.who,'anna');assert.deepEqual(after.said,[]);assert.equal(kept.get('maps.services.v1:/'),'{"waits":true}');
 assert.ok(![...after.reasons].some(r=>r==='signed_out'||r==='account_changed'));
});
test('S-051 back from the sign-in page and still nobody: one clear message, and nothing leads away again',async()=>{
 const before=await open();await before.c.signIn();before.stop();
 const after=await open();assert.match(after.message,/^You are not signed in yet\. .*cookies/);assert.equal(went.length,1);
 await after.c.refresh();assert.match(after.message,/^You are not signed in yet/,'it stays to be read');
 after.stop();const again=await open();assert.equal(again.message,'','and is said once');assert.equal(went.length,1);
});
test('S-052 after an hour of sleep the same person goes on: the work was hidden, never given up',async()=>{
 signInToApp();const page=await open();page.reasons.length=0;
 await look(()=>{maps.record=null;maps.challenge=null;later(3600000);});
 assert.equal(page.who,'anna');assert.equal(asked(),2);assert.equal(page.message,'');
 assert.ok(!page.reasons.includes('authority_changed')&&!page.reasons.includes('account_changed'),page.reasons.join());
});
test('S-052 while the app does not answer, the work stays hidden and kept, and it is asked again',async()=>{
 signInToApp();const page=await open();page.reasons.length=0;app.down=true;maps.record=null;maps.challenge=null;later(3600000);
 await page.c.refresh();assert.equal(page.who,null);assert.match(page.message,/could not be checked/);assert.deepEqual(page.reasons,['authority_unavailable']);
 const before=asked();await page.c.refresh();assert.equal(asked(),before,'not with every check');
 app.down=false;later(QUIET_AGAIN_MS);await page.c.refresh();assert.equal(page.who,'anna');assert.equal(page.message,'');assert.deepEqual(page.reasons,['authority_unavailable']);
});
test('S-052 the app says that nobody is signed in: then the work is given up',async()=>{
 signInToApp();const page=await open();page.reasons.length=0;app.session=null;maps.record=null;maps.challenge=null;
 await page.c.refresh();assert.deepEqual(page.reasons,['authority_unavailable','authority_changed']);assert.match(page.message,/session ended/);
});
test('S-053 another person is signed in to the app now: the first one\'s work is removed',async()=>{
 signInToApp();const page=await open();page.reasons.length=0;signInToApp('bert','s2');maps.record=null;maps.challenge=null;
 await page.c.refresh();assert.equal(page.who,'bert');assert.deepEqual(page.reasons,['authority_unavailable','account_changed']);
});
test('S-054 after a sign-out on Maps a reload stays signed out, and the app is signed out too',async()=>{
 signInToApp();const page=await open();await page.c.logout();
 assert.match(page.message,/^Signed out\./);assert.deepEqual(app.ended,['s1']);assert.equal(shared.has(MARK),false);assert.equal(cookies.size,0,'a confirmed sign-out leaves no mark');
 page.stop();later(QUIET_MS);const again=await open();assert.equal(again.who,null);assert.deepEqual(app.ended,['s1']);
});
test('S-055 after a confirmed sign-out a new sign-in in the app counts on Maps again',async()=>{
 signInToApp();const page=await open();await page.c.logout();signInToApp('anna','s2');
 await look(()=>later(QUIET_MS));assert.equal(page.who,'anna');assert.deepEqual(app.ended,['s1']);
});
test('S-056 a sign-out that the server never heard of is sent again, and nobody is signed in meanwhile',async()=>{
 signInToApp();const page=await open();maps.down=true;await page.c.logout();
 assert.match(page.message,/could not be confirmed/);assert.equal(shared.get(MARK),ref('s1'));assert.equal([...cookies.values()][0],ref('s1'));
 page.stop();calls.length=0;const again=await open();
 assert.equal(again.who,null);assert.equal(asked(),0);assert.match(again.message,/could not be confirmed/);assert.equal(again.c.leaving(),true);
 maps.down=false;later(QUIET_AGAIN_MS);await again.c.refresh();
 assert.match(again.message,/^Signed out\./);assert.deepEqual(app.ended,['s1']);assert.equal(shared.has(MARK),false);assert.equal(asked(),0);
});
test('S-056 while the server repeats the sign-out, the page asks the app nothing',async()=>{
 signInToApp();const page=await open();app.logoutDown=true;await page.c.logout();assert.match(page.message,/pending/);const before=asked();
 for(let i=0;i<3;i++){later(QUIET_AGAIN_MS);await page.c.refresh();}
 await look();assert.equal(asked(),before);assert.equal(page.who,null);
});
test('S-062 "Sign out" after the record had ended also ends the session at the app, and says so only then',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;app.down=true;
 await page.c.logout();assert.match(page.message,/could not be confirmed/);assert.ok(!page.said.some(v=>/^Signed out\. Private content is hidden\.$/.test(v)));
 await page.c.refresh();assert.equal(page.who,null);assert.match(page.message,/could not be confirmed/);
 app.down=false;later(QUIET_AGAIN_MS);await page.c.refresh();
 assert.match(page.message,/^Signed out\./);assert.deepEqual(app.ended,['s1']);assert.equal(page.who,null);assert.equal(shared.has(MARK),false);
});
test('S-062 the same when somebody signed in to the app anew: that session is taken and not ended',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;app.down=true;await page.c.logout();
 app.down=false;signInToApp('anna','s2');later(QUIET_AGAIN_MS);await page.c.refresh();
 assert.equal(page.who,'anna');assert.deepEqual(app.ended,[]);assert.equal(shared.has(MARK),false);
});
test('"Sign in" finishes an open sign-out first, so that it does not end the new session',async()=>{
 signInToApp();const page=await open();maps.down=true;await page.c.logout();maps.down=false;
 await page.c.signIn();assert.deepEqual(app.ended,['s1']);assert.equal(shared.has(MARK),false);assert.equal(went.length,1);
});
test('S-057 two tabs open at the same time are both signed in',async()=>{
 signInToApp();const [one,two]=await Promise.all([open(),open()]);await settle();
 assert.equal(one.who,'anna');assert.equal(two.who,'anna');assert.deepEqual([...one.said,...two.said],[]);
});
test('S-057 the same when the other tab used up the challenge in between',async()=>{
 signInToApp();const page=await open({draw:false}),serveNow=globalThis.fetch;
 globalThis.fetch=async(url,options)=>{const answer=await serveNow(url,options);if(String(url).endsWith('maps-pass')&&!maps.record){maps.record={session:'s1',person:'anna',expires:Date.now()+15*60000};maps.challenge=null;}return answer;};
 page.c.mapDrawn();await settle();assert.equal(page.who,'anna');assert.equal(asked(),1);
});
test('a sign-out while the question is on its way wins',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;let go;const serveNow=globalThis.fetch;
 globalThis.fetch=async(url,options)=>{if(String(url).endsWith('maps-pass')){const answer=await serveNow(url,options);await new Promise(r=>go=r);return answer;}return serveNow(url,options);};
 const check=page.c.refresh();await settle();app.session=null;maps.down=true;await page.c.logout();const said=page.reasons.length;go();await check;await settle();
 assert.equal(page.who,null);assert.equal(shared.get(MARK),ref('s1'));assert.equal(page.reasons.length,said,'the late answer changes nothing');assert.match(page.message,/could not be confirmed/);
});
test('a hidden or offline page asks nothing',async()=>{
 signInToApp();document.visibilityState='hidden';const page=await open();assert.equal(asked(),0);
 document.visibilityState='visible';navigator.onLine=false;await page.c.refresh();assert.equal(asked(),0);
 navigator.onLine=true;window.fire('online');await settle();assert.equal(page.who,'anna');
});
test('the record is renewed when a third of its time is left, and only while the page is looked at',async()=>{
 signInToApp();const page=await open(),renewals=()=>calls.filter(v=>v==='refresh').length;assert.equal(renewals(),0);
 maps.record.expires=Date.now()+RENEW_MS+60000;await page.c.refresh();assert.equal(renewals(),0);
 maps.record.expires=Date.now()+RENEW_MS-1000;document.visibilityState='hidden';await page.c.refresh();assert.equal(renewals(),0);
 document.visibilityState='visible';await page.c.refresh();await settle();assert.equal(renewals(),1);assert.ok(maps.record.expires>Date.now()+RENEW_MS);
});
test('a clock that is wrong on this computer signs nobody out',async()=>{
 signInToApp();const page=await open();maps.record.expires=Date.now()-3600000;globalThis.fetch=(f=>async(url,options)=>String(url).endsWith('/refresh')?json(200,{refreshed:true}):f(url,options))(globalThis.fetch);
 await page.c.refresh();assert.equal(page.who,'anna');
});
test('a tab that was put away learns of a sign-out that is finished by now, once',async()=>{
 assert.equal(await signedOutMeanwhile(),false);
 const load=async n=>import('../../apps/web/src/auth-lifecycle.ts?tab='+n);
 const first=await load(1);assert.equal(await first.signedOutMeanwhile(),false,'a new tab has nothing to forget');
 shared.set('maps-signed-out:/','another tab');
 const second=await load(2);assert.equal(await second.signedOutMeanwhile(),true);assert.equal(await second.signedOutMeanwhile(),false);
 assert.equal(await (await load(3)).signedOutMeanwhile(),false);
});

/** What the browser tells the other tabs when one of them changes the storage. */
const tell=(key,newValue='')=>window.fire('storage',{key,newValue});
const count=name=>calls.filter(v=>v===name).length;
test('S-055 a tab that slept through the end of its sign-out does not end the session that was started since',async()=>{
 signInToApp();const slept=await open(),other=await open();maps.down=true;await other.c.logout();await slept.c.refresh();assert.equal(slept.who,null);assert.equal(slept.c.leaving(),true);slept.stop();
 maps.down=false;later(QUIET_AGAIN_MS);await other.c.refresh();assert.deepEqual(app.ended,['s1']);
 signInToApp('anna','s2');later(QUIET_AGAIN_MS);await look();assert.equal(maps.record.session,'s2');
 // No event reached it. With storage switched off it even still believes in the sign-out of s1; the server does not.
 slept.c.kept=false;later(QUIET_AGAIN_MS);await slept.c.refresh();
 assert.deepEqual(app.ended,['s1'],'the new session lives');assert.equal(slept.who,'anna');assert.equal(shared.has(MARK),false);
});
test('a page that the browser had put away reads the mark again, and asks who it is',async()=>{
 signInToApp();const page=await open();maps.down=true;await page.c.logout();maps.down=false;
 shared.clear();cookies.clear();maps.record=null;signInToApp('anna','s2');calls.length=0;later(QUIET_AGAIN_MS);
 window.fire('pageshow',{persisted:true});await settle();
 assert.equal(count('logout-status'),0);assert.equal(page.who,'anna');assert.equal(asked(),1);assert.deepEqual(app.ended,[]);
});
test('another tab is told "Signed out" only when that is true for the app too',async()=>{
 signInToApp();const one=await open(),two=await open();two.said.length=0;two.reasons.length=0;maps.down=true;await one.c.logout();tell(MARK,ref('s1'));await settle();assert.match(two.message,/pending/);await two.c.refresh();
 assert.deepEqual(two.reasons,['signed_out']);assert.ok(two.said.length>0&&two.said.every(v=>!/^Signed out\./.test(v)),two.said.join('|'));assert.match(two.message,/could not be confirmed/);
 maps.down=false;later(QUIET_AGAIN_MS);await one.c.refresh();tell(MARK);await settle();tell('maps-signed-out:/','x');await settle();
 assert.match(two.message,/^Signed out\./);
});
test('a tab that missed the sign-out event says the same with its next check',async()=>{
 signInToApp();const one=await open(),two=await open();two.said.length=0;maps.down=true;await one.c.logout();await two.c.refresh();
 assert.ok(two.said.every(v=>!/^Signed out\./.test(v)),two.said.join('|'));assert.match(two.message,/could not be confirmed/);
});
test('a sign-out that was over before another tab saw its mark closes that tab as well, and its later work is kept',async()=>{
 signInToApp();const one=await open(),two=await open();two.reasons.length=0;await one.c.logout();assert.equal(shared.has(MARK),false);
 const last=shared.get('maps-signed-out:/');kept.delete('maps-signed-out:/');tell('maps-signed-out:/',last);await settle();
 assert.deepEqual(two.reasons,['signed_out']);assert.match(two.message,/^Signed out\./);assert.equal(two.who,null);assert.equal(kept.get('maps-signed-out:/'),last,'a reload does not take it for news');
});
test('the message about the end stays the right one when the tab was hidden in between',async()=>{
 signInToApp();const page=await open();await page.c.logout();await look();assert.match(page.message,/^Signed out\./);
 signInToApp('anna','s2');later(QUIET_MS);await look();assert.equal(page.who,'anna');assert.equal(page.message,'');
 app.session=null;maps.record=null;maps.challenge=null;later(QUIET_MS);await page.c.refresh();assert.match(page.message,/session ended/);
 await look();assert.match(page.message,/session ended/);
});
test('S-049 the app did not answer at first: it is asked again, three times in all, until the tab is shown anew',async()=>{
 signInToApp();app.down=true;const page=await open();for(let i=0;i<5;i++){later(QUIET_AGAIN_MS);await page.c.refresh();}
 assert.equal(asked(),3);assert.deepEqual(page.said,[]);
 later(QUIET_AGAIN_MS);await look();assert.equal(asked(),4);app.down=false;later(QUIET_AGAIN_MS);await page.c.refresh();assert.equal(page.who,'anna');
});
test('a browser that keeps no cookie of Maps is not asked without end, and is told why',async()=>{
 const before=await open();await before.c.signIn();before.stop();signInToApp();maps.keepsNoCookie=true;later(QUIET_MS);
 const page=await open();assert.equal(page.who,null);assert.match(page.message,/allow cookies/);assert.equal(page.c.getSnapshot().checking,false);
 for(let i=0;i<5;i++){later(QUIET_AGAIN_MS);await page.c.refresh();}assert.equal(asked(),2);
});
test('the same while work is hidden: once a minute, not with every check',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;maps.keepsNoCookie=true;await page.c.refresh();assert.match(page.message,/could not be checked/);
 const before=asked();later(QUIET_MS+1000);await page.c.refresh();assert.equal(asked(),before);later(QUIET_AGAIN_MS);await page.c.refresh();assert.equal(asked(),before+1);
});
test('a clock that is slow on this computer does not keep the record from being renewed',async()=>{
 maps.ahead=3600000;signInToApp();const page=await open();assert.equal(count('refresh'),0);
 maps.record.expires=Date.now()+maps.ahead+RENEW_MS-2000;await page.c.refresh();await settle();assert.equal(count('refresh'),1);
});
test('a renewal that is refused is not repeated with every check',async()=>{
 signInToApp();const page=await open();maps.refuses=true;maps.record.expires=Date.now()+RENEW_MS-2000;
 for(let i=0;i<3;i++)await page.c.refresh();await settle();assert.equal(count('refresh'),1);later(QUIET_MS);await page.c.refresh();await settle();assert.equal(count('refresh'),2);
});
test('S-056 a pass meets a sign-out that the server still repeats: nobody is signed in, and the mark stays',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;app.down=true;await page.c.logout();
 app.down=false;app.logoutDown=true;later(QUIET_AGAIN_MS);await page.c.refresh();
 assert.match(page.message,/pending/);assert.equal(page.who,null);assert.equal(shared.get(MARK),ref('s1'));assert.equal(cookies.size,1);assert.deepEqual(app.ended,[]);
 assert.equal(JSON.parse(logs.at(-1)).outcome,'signing_out');
});
test('S-062 the mark goes to the server again before a pass, when the browser lost its cookie',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;app.down=true;await page.c.logout();cookies.clear();
 app.down=false;later(QUIET_AGAIN_MS);await page.c.refresh();assert.deepEqual(app.ended,['s1']);assert.equal(page.who,null);
});
test('an open sign-out is finished at most once a minute',async()=>{
 signInToApp();const page=await open();maps.record=null;maps.challenge=null;app.down=true;await page.c.logout();later(QUIET_AGAIN_MS);const before=asked();
 for(let i=0;i<4;i++){later(1000);await page.c.refresh();}assert.equal(asked(),before+1);
});
test('a sign-out that the server refuses is sent once a minute, not with every check',async()=>{
 signInToApp();const page=await open();maps.refuses=true;await page.c.logout();assert.equal(count('logout'),1);
 for(let i=0;i<4;i++){later(1000);await page.c.refresh();}assert.equal(count('logout'),2);assert.match(page.message,/could not be confirmed/);
 maps.refuses=false;later(QUIET_AGAIN_MS);await page.c.refresh();assert.deepEqual(app.ended,['s1']);assert.match(page.message,/^Signed out\./);
});
test('"Sign in" waits three seconds for an open sign-out, not longer',async t=>{
 signInToApp();const page=await open();maps.down=true;await page.c.logout();globalThis.fetch=()=>new Promise(()=>{});
 t.mock.timers.enable({apis:['setTimeout']});const going=page.c.signIn();await new Promise(r=>setImmediate(r));t.mock.timers.tick(2900);await new Promise(r=>setImmediate(r));assert.equal(went.length,0);
 t.mock.timers.tick(200);await going;assert.equal(went.length,1);
});
test('the cookie of the mark is for Maps alone and lasts a day',async()=>{
 const lines=[],held=Object.getOwnPropertyDescriptor(document,'cookie');Object.defineProperty(document,'cookie',{...held,set(v){lines.push(v);held.set.call(document,v);}});
 try{signInToApp();const page=await open();maps.down=true;await page.c.logout();}finally{Object.defineProperty(document,'cookie',held);}
 assert.match(lines[0],/^__Host-maps-signout-[0-9a-f]{8}=s1r{41}; Path=\/; Secure; SameSite=Strict; Max-Age=86400$/);
});
