import {test} from 'node:test';
import assert from 'node:assert/strict';
import {field,pressTwice,type,document} from './live.mjs';
import {B,booking,button,buttons,confirmed,door,E,ELEVEN,good,ME,NOW,O,offer,OTHER,OUT,P,press,profile,refuse,settle,signedInAs,TEN,visit,words} from './services-world.mjs';

const HOME={home:{id:'h',kind:'home',label:'12 Lake Road',point:[77.61,12.98]},starred:[]},IN=signedInAs(ME);
const HOLD='POST /marketplace/bookings',CONFIRM=HOLD+'/'+B+'/confirm';
const holds=w=>w.asked.filter(a=>a.key===HOLD);
const show=w=>w.do(p=>p.work.show({id:P,name:'Asha Rao',point:[77.605,12.975]}));
const start=(w,more={})=>w.do(p=>{p.work.show({id:P,name:'Asha Rao'});p.work.goOn({provider:P,offering:O,startsAt:TEN,...more});});
async function toCheck(w){await type(field('Name of the person'),'Meena');await press(field('I am 18 or older'));await press(button('Check the booking'));}
/** The page loaded anew in the same tab, as after a sign-in or a reload. */
async function reload(t,w,options){const id=w.page().reference;await w.end();return visit(t,{carry:true,start:id?{provider:id}:undefined,places:HOME,...options});}

test('S-162 the page of a provider has the service, the first free times and one way on',async t=>{
 const w=await visit(t);await show(w);
 assert.equal(w.level(),'provider');assert.match(words(),/Tap repair/);assert.match(words(),/₹600/);
 // The free times that anybody may know: all of them need a sign-in, so nothing was asked that would be refused.
 assert.equal(w.questions('GET /marketplace/providers/'+P+'/slots').length,0);
 assert.match(words(),/10:00/);assert.match(words(),/11:00/);
});
test('S-163 not signed in: the time leads to the sign-in and, on the page loaded after it, back to the same step with that time',async t=>{
 const w=await visit(t);await show(w);
 await press(button(/10:00/));await press(button(/Continue|Book/));
 assert.equal(w.page().asks,1);assert.equal(w.level(),'account');assert.equal(holds(w).length,0);
 const after=await reload(t,w,{session:IN});
 assert.equal(after.level(),'booking');assert.match(words(),/Step 2 of 3/);assert.match(words(),/Tue 5 Jan, 10:00/);
 assert.deepEqual(after.page().navigation.stack.slice(-2),['provider','booking']);
});
test('S-164 a booking at home asks for the address: a saved one, or the middle of the map with words from near it',async t=>{
 const near={schema_version:'x'};
 const w=await visit(t,{session:IN,places:HOME,answers:{'GET /reverse':{status:500,body:near}}});await start(w);
 assert.match(words(),/Home, 12 Lake Road/);
 await press(button('Choose a point on the map'));assert.equal(w.page().work.aiming,true);
 await press(button('Use the middle of the map'));assert.equal(w.page().work.aiming,false);
 // No address is known there, so the point itself is written down, and it is chosen at once.
 assert.match(words(),/Point on the map, 12\.97160, 77\.59460/);
 await toCheck(w);
 assert.deepEqual(holds(w)[0].body.place,{line:'12.97160, 77.59460',lat:12.9716,lon:77.5946});
 assert.equal(holds(w)[0].body.channel,'MAPS');assert.equal(holds(w)[0].options.headers['X-CSRF-Token'],'c'.repeat(43));
});
test('S-164 where the steps cover the map, it is shown before a point is taken',async t=>{
 const w=await visit(t,{session:IN,places:HOME,covered:true});await start(w);
 await press(button('Choose a point on the map'));
 assert.match(words(),/Move the map to the place/);assert.ok(button('Use the middle of the map'));assert.equal(w.questions('GET /reverse').length,0);assert.equal(w.told.covered,false,'the sheet still covers the map');
 await press(button('Cancel'));
 assert.equal(w.page().work.aiming,false);assert.doesNotMatch(words(),/Move the map to the place/);assert.ok(button('Choose a point on the map'));
 await press(button('Choose a point on the map'));await w.do(p=>p.navigation.home());assert.equal(w.page().work.aiming,false,'the cross stays on the map');
});
test('on a phone the steps come back over the map once the point is taken, so that the last one is read whole',async t=>{
 const w=await visit(t,{session:IN,places:HOME,covered:true,answers:{'GET /reverse':{status:500,body:{}}}});await start(w);
 await press(button('Choose a point on the map'));assert.equal(w.told.covered,false);
 await press(button('Use the middle of the map'));assert.equal(w.page().work.aiming,false);assert.equal(w.told.covered,true,'the steps stay half hidden');
 await press(button('Choose a point on the map'));await press(button('Cancel'));assert.equal(w.told.covered,true);
 await w.end();const half=await visit(t,{session:IN,places:HOME});await start(half);
 await press(button('Choose a point on the map'));await press(button('Cancel'));assert.ok(!half.told.covered,'a sheet that was low stays low');
 // Pulled up again in between: it makes way once more, and comes back.
 await press(button('Choose a point on the map'));await half.do(()=>{half.told.covered=true;half.redraw();});
 await press(button('Use the middle of the map'));assert.equal(half.told.covered,false);await press(button('Use the middle of the map'));assert.equal(half.told.covered,true);
});
test('a point that was cancelled while its address is looked up is not taken, and raises no sheet over another level',async t=>{
 let near;const w=await visit(t,{session:IN,places:HOME,covered:true,answers:{'GET /reverse':()=>new Promise(done=>{near=done;})}});await start(w);
 await press(button('Choose a point on the map'));await press(button('Use the middle of the map'));const first=near;await press(button('Cancel'));
 await press(button('Choose a point on the map'));await w.do(()=>first({status:500,body:{}}));
 assert.doesNotMatch(words(),/Point on the map/);assert.equal(w.page().work.aiming,true,'the old answer ended the new choice');
 await press(button('Use the middle of the map'));await w.do(p=>p.navigation.open('directions'));await w.do(()=>near({status:500,body:{}}));
 assert.equal(w.level(),'directions');assert.equal(w.told.covered,false,'the sheet rose over the directions');
});
test('a booking goes through its steps and ends at the booking itself; what was typed is then forgotten',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await toCheck(w);
 assert.match(words(),/Step 3 of 3/);assert.match(words(),/12 Lake Road/);
 await press(button(/^Book /));
 assert.equal(w.questions(CONFIRM).length,1);assert.equal(w.level(),'booking');assert.equal(w.questions('GET /marketplace/bookings/'+B).length,1);
 assert.equal(Object.keys(sessionStorage).filter(key=>key.includes('draft')).length,0);
 assert.equal(w.page().work.visit.booking,B);
});
test('S-168 a double tap makes one booking, and a lost answer is asked again under the same number',async t=>{
 let answer='lost';const w=await visit(t,{session:IN,places:HOME,answers:{[HOLD]:()=>answer}});await start(w);
 await type(field('Name of the person'),'Meena');await press(field('I am 18 or older'));
 await pressTwice(button('Check the booking'));
 assert.equal(holds(w).length,1);assert.match(words(),/Nothing you typed is lost/);
 answer=good(booking());await press(button('Check the booking'));
 assert.equal(holds(w).length,2);assert.equal(holds(w)[1].body.requestId,holds(w)[0].body.requestId);
 await pressTwice(button(/^Book /));
 assert.equal(w.questions(CONFIRM).length,1);
});
test('S-169 the time goes to somebody else: the next times are shown, with the reason, and the rest stays',async t=>{
 const w=await visit(t,{session:IN,places:HOME,answers:{[HOLD]:refuse('TIME_TAKEN','Somebody else has just booked this time')}});await start(w);
 w.routes['GET /marketplace/providers/'+P+'/slots']=good({timeZone:'Asia/Kolkata',days:[{day:'2027-01-05',starts:[{at:ELEVEN,wall:'11:00'}]}]});
 await toCheck(w);
 assert.match(words(),/Step 1 of 3/);assert.match(words(),/Somebody else has just booked this time/);
 await press(button(/11:00/));await press(button(/Continue with/));
 assert.equal(field('Name of the person').value,'Meena');
});
test('S-165 after a sure visit to the provider the way there is offered; before it is sure, and for a visit at home, it is not',async t=>{
 const at={visitMode:'AT_PROVIDER',providerPlace:{sight:'FULL',line:'4 Hill Street',lat:12.99,lon:77.62}};
 const w=await visit(t,{session:IN,answers:{['GET /marketplace/bookings/'+B]:good(confirmed(at))}});
 await w.do(p=>p.work.book({booking:B}));
 await press(button('Directions'));
 assert.deepEqual([w.directions[0].endpoint.point,w.directions[0].endpoint.label,w.level(),w.directions[0].endpoint.saved],[[77.62,12.99],'Asha Rao','directions',true]);
 for(const other of [confirmed(),confirmed({providerPlace:at.providerPlace}),booking({...at,state:'REQUESTED'})]){
  const next=await visit(t,{session:IN,answers:{['GET /marketplace/bookings/'+B]:good(other)}});await next.do(p=>p.work.book({booking:B}));
  assert.match(words(),/Asha Rao/);assert.equal(buttons('Directions').length,0);await next.end();
 }
});
test('S-229 directions in the middle of a booking, and back: everything typed is still there',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);
 await type(field('Name of the person'),'Meena');await type(field('Flat or house number'),'4B');
 await w.do(p=>p.navigation.open('directions'));assert.doesNotMatch(words(),/Step 2/);
 await w.do(p=>p.navigation.back());
 assert.equal(w.level(),'booking');assert.equal(field('Name of the person').value,'Meena');assert.equal(field('Flat or house number').value,'4B');
});
test('S-170 a reload and a link return to the provider; the link has the provider and nothing else, and the draft waits in the tab',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);
 assert.equal(w.page().reference,P);assert.doesNotMatch(JSON.stringify(history.state),/[0-9a-f]{8}-/);
 await type(field('Name of the person'),'Meena');
 const again=await reload(t,w,{session:IN});
 assert.equal(again.level(),'booking');assert.equal(field('Name of the person').value,'Meena');
 await again.end();sessionStorage.clear();history.state=null;
 const friend=await visit(t,{carry:true,start:{provider:P}});
 assert.equal(friend.level(),'provider');assert.match(words(),/Tap repair/);assert.equal(friend.page().work.provider.name,'Asha Rao');
});
test('what was typed is hidden while the sign-in is not sure, waits for the same account and goes with a sign-out',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await type(field('Name of the person'),'Meena');
 await w.do(p=>p.controller.clear('hidden','inactive'));
 // The session is still known, so nothing changes until it is not.
 assert.match(words(),/Lake Road/);
 // It could not be asked for: everything stays where it is and nobody sees it.
 await w.become(null);
 assert.doesNotMatch(words(),/Lake Road|Step 2/);assert.match(document.body.textContent,/Lake Road/);assert.match(words(),/Checking/i);
 await w.become(IN);assert.match(words(),/Lake Road/);assert.equal(field('Name of the person').value,'Meena');
 await w.become(OUT);
 assert.match(words(),/Sign in to go on with your booking/);assert.doesNotMatch(document.body.textContent,/Lake Road/);
 await w.become(IN);
 assert.equal(field('Name of the person').value,'Meena');
 await w.do(p=>p.controller.clear('','signed_out'));
 assert.equal(w.level(),'provider');assert.equal(Object.keys(sessionStorage).length,0);
});
test('somebody else who signs in finds nothing of the one before',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await type(field('Name of the person'),'Meena');
 const other=await reload(t,w,{session:signedInAs(OTHER)});
 assert.notEqual(other.level(),'booking');assert.doesNotMatch(JSON.stringify(Object.keys(sessionStorage).map(k=>sessionStorage.getItem(k))),/Meena/);
});
test('S-166 messages arrive while the chat is open, and none are asked for behind another level',async t=>{
 const seen=n=>({seq:n,id:'m'+n,senderId:OTHER,content:'Message '+n,messageType:'TEXT',timestamp:NOW});let messages=[seen(1)];
 const chat='/chat/sessions',s=E;
 const w=await visit(t,{session:IN,answers:{['POST '+chat]:good({sessionId:s,writable:true,participants:[{entityId:ME,entityType:'CUSTOMER',userId:ME},{entityId:OTHER,entityType:'PROVIDER',userId:OTHER,displayName:'Asha Rao'}]}),
  ['GET '+chat+'/'+s+'/history']:()=>good({hasMore:false,messages,read:[]}),['POST '+chat+'/'+s+'/read']:good(null)}});
 await w.do(p=>p.work.book({booking:B}));t.mock.timers.enable({apis:['setTimeout']});
 await press(button(/message|chat/i));assert.match(words(),/Message 1/);
 messages=[seen(1),seen(2)];t.mock.timers.tick(30_000);await w.do(()=>{});
 assert.match(words(),/Message 2/);
 await w.do(p=>p.navigation.open('directions'));const before=w.questions('GET '+chat).length;
 t.mock.timers.tick(60_000);await w.do(()=>{});
 assert.equal(w.questions('GET '+chat).length,before);
});
test('a question before a booking opens the chat for somebody signed in; it names nobody',async t=>{
 const w=await visit(t,{session:IN,answers:{'POST /marketplace/enquiries':good({id:E}),'POST /chat/sessions':refuse('SESSION_CLOSED','This chat is closed')}});await show(w);
 await press(button('Ask a question'));
 assert.deepEqual(w.questions('POST /marketplace/enquiries')[0].body,{providerId:P,name:'Customer'});
 assert.deepEqual(w.questions('POST /chat/sessions')[0].body,{sessionType:'SERVICE_ENQUIRY',referenceId:E});assert.equal(w.level(),'booking');
});
test('a question asked while signed out is sent after the sign-in, once',async t=>{
 const answers={'POST /marketplace/enquiries':good({id:E}),'POST /chat/sessions':refuse('SESSION_CLOSED','This chat is closed')};
 const w=await visit(t,{answers});await show(w);await press(button('Ask a question'));
 assert.equal(w.level(),'account');assert.equal(w.questions('POST /marketplace/enquiries').length,0);
 const after=await reload(t,w,{session:IN,answers});for(let i=0;i<3;i++)await settle();
 assert.equal(after.questions('POST /marketplace/enquiries').length,1);assert.equal(after.level(),'booking');assert.equal(after.questions('POST /chat/sessions')[0].body.referenceId,E);
 await after.do(p=>p.navigation.back());assert.equal(after.level(),'provider');assert.equal(after.questions('POST /marketplace/enquiries').length,1);
});
test('the answer to a question calls nobody back, and a refusal stays with its provider',async t=>{
 let answer;const w=await visit(t,{session:IN,answers:{'POST /marketplace/enquiries':()=>new Promise(done=>{answer=done;}),['GET /marketplace/providers/'+OTHER]:good({...profile,providerId:OTHER,name:'Binu Das'})}});
 await show(w);await press(button('Ask a question'));await w.do(p=>p.navigation.home());answer(good({id:E}));await w.do(()=>{});
 assert.equal(w.level(),'home');
 w.routes['POST /marketplace/enquiries']=refuse('NOT_ASKABLE','This provider cannot be asked now');
 await show(w);await press(button('Ask a question'));assert.match(words(),/cannot be asked now/);
 await w.do(p=>p.work.show({id:OTHER,name:'Binu Das'},true));assert.match(words(),/Ask a question/);assert.doesNotMatch(words(),/cannot be asked now/);
});
test('after the last tap the title of the sheet has the focus, and it is said that it is booked',async t=>{
 for(const [state,said] of [['CONFIRMED',/Booked/],['REQUESTED',/The provider has to accept/]]){
  const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:good(confirmed({state}))}});await start(w);await toCheck();await press(button(/^Book|^Ask for/));
  assert.equal(document.activeElement.id,'map-panel');
  assert.ok([...document.querySelectorAll('p')].some(p=>p.getAttribute('role')==='status'&&said.test(p.textContent)),'nothing is announced');await w.end();
 }
});
test('a page that is loaded after a sign-out in another tab keeps nothing that was typed',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await type(field('Name of the person'),'Meena');const id=w.page().reference;await w.end();
 localStorage.setItem('maps-signout:/','1');
 const again=await visit(t,{carry:true,start:{provider:id},places:HOME});for(let i=0;i<3;i++)await settle();
 assert.deepEqual(Object.keys(sessionStorage).filter(k=>/service/.test(k)),[]);assert.doesNotMatch(document.body.textContent,/Lake Road/);assert.notEqual(again.level(),'booking');
});
test('a booking whose sign-in ran out waits for its own person and leads nobody else there',async t=>{
 const w=await visit(t,{session:IN});await w.do(p=>p.work.book({booking:B}));await w.become(OUT);
 await press(button('Sign in'));assert.equal(w.level(),'account');
 // The sign-in loads the page anew.
 const after=await reload(t,w,{session:signedInAs(OTHER)});
 assert.notEqual(after.level(),'booking');assert.equal(after.questions('GET /marketplace/bookings/'+B).length,0);assert.equal(Object.keys(sessionStorage).length,0);
});
test('a link names the place that was opened over a provider, not the provider beneath it',async t=>{
 const w=await visit(t);await show(w);assert.equal(w.page().reference,P);
 await w.do(p=>p.navigation.open('place'));assert.equal(w.page().reference,undefined);
 await w.do(p=>p.navigation.back());assert.equal(w.page().reference,P);
});
test('a time that was taken since is not offered to somebody who is not signed in',async t=>{
 const w=await visit(t);await show(w);assert.match(words(),/10:00/);
 w.routes['GET /marketplace/providers/'+P]=good({...profile,services:[{...offer,firstStarts:[ELEVEN],nextFreeAt:ELEVEN}]});
 await w.do(p=>p.navigation.home());await show(w);
 assert.doesNotMatch(words(),/10:00/);assert.match(words(),/11:00/);
});
test('S-239 a provider who has left says so and takes their pin off the map; a fault does not',async t=>{
 const w=await visit(t,{answers:{['GET /marketplace/providers/'+P]:refuse('NO_SUCH_PROVIDER','There is no such provider',404)}});await show(w);
 assert.match(words(),/This provider isn't available now/);assert.deepEqual(w.gone,[P]);assert.equal(buttons('Try again').length,0);
 await press(button('Look for others'));assert.equal(w.level(),'services');
 await w.end();const down=await visit(t,{answers:{['GET /marketplace/providers/'+P]:door(503,'SERVICES_UNAVAILABLE')}});await show(down);
 assert.match(words(),/Services aren't available right now/);assert.deepEqual(down.gone,[]);
 down.routes['GET /marketplace/providers/'+P]=good(profile);await press(button('Try again'));assert.match(words(),/Tap repair/);
});

test('a sign-in that ended after a check that failed is noticed: the way on is there, and nothing of the booking is',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await type(field('Name of the person'),'Meena');
 await w.become({broken:true});assert.match(words(),/Checking your sign-in/);
 let left=0;w.page().controller.register({validate:async()=>{},clear:reason=>{if(reason==='authority_changed')left++;}});
 await w.become(OUT);
 assert.ok(button('Sign in'));assert.doesNotMatch(words(),/Lake Road/);assert.equal(left,1,'the directions keep the private point');
 await w.become(OUT);assert.equal(left,1);
 await w.become(IN);assert.equal(field('Name of the person').value,'Meena');
});
test('what one account typed leaves the tab as soon as another one is there',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await type(field('Name of the person'),'Meena');await w.do(p=>p.navigation.home());
 const drafts=()=>Object.keys(sessionStorage).filter(key=>key.includes('draft')).length;assert.equal(drafts(),1);
 await reload(t,w,{session:signedInAs(OTHER)});assert.equal(drafts(),0);
});
test('what waits for a sign-in is for the provider it was meant for, and for whoever was here last',async t=>{
 const Q='77777777-7777-4777-8777-777777777777',ASK='POST /marketplace/enquiries';
 const answers={['GET /marketplace/providers/'+Q]:good({...profile,providerId:Q,name:'Binu Das'}),[ASK]:good({id:E}),'POST /chat/sessions':refuse('NO_SUCH_CHAT','There is no such chat',404)};
 const w=await visit(t,{answers});await show(w);await press(button('Ask a question'));await w.do(p=>p.navigation.back());
 await w.do(p=>p.work.show({id:Q,name:'Binu Das'}));await w.become(IN);await show(w);
 assert.equal(w.questions(ASK).length,0,'a question was sent that nobody asked');
 await w.become(OUT);await press(button(/10:00/));await press(button(/Continue|Book/));await w.do(p=>p.navigation.back());await w.do(p=>p.work.show({id:Q,name:'Binu Das'}));
 await w.become(IN);assert.equal(w.level(),'provider','the time of one opens beside the page of another');await w.do(p=>p.navigation.home());await show(w);
 await w.become(OUT);await press(button('Ask a question'));
 const after=await reload(t,w,{session:signedInAs(OTHER),answers});assert.equal(after.questions(ASK).length,0,'somebody else asked');
});
test('a booking that is answered after its steps are gone is told, and nobody books twice',async t=>{
 let answer;const answers={[CONFIRM]:()=>new Promise(done=>{answer=done;})};
 const w=await visit(t,{session:IN,places:HOME,answers});await start(w);await toCheck();await press(button(/^Book /));
 await w.do(p=>p.navigation.back());assert.equal(w.level(),'provider');
 await w.do(()=>answer(good(confirmed())));
 assert.match(words(),/Booked/);await press(button('Show the booking'));
 assert.equal(w.page().work.visit.booking,B);await w.do(p=>p.navigation.back());assert.doesNotMatch(words(),/Show the booking/);
 // The sign-in ends in that very moment: after it the booking is there, and not step 1.
 await start(w);await toCheck();await press(button(/^Book /));await w.become(OUT);await w.do(()=>answer(good(confirmed())));
 await press(button('Sign in'));const after=await reload(t,w,{session:IN});
 assert.equal(after.level(),'booking');assert.equal(after.page().work.visit.booking,B);
});
test('a booking that is answered after somebody else has signed in is not told to them',async t=>{
 let answer;const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:()=>new Promise(done=>{answer=done;})}});await start(w);await toCheck();await press(button(/^Book /));
 await w.become(signedInAs(OTHER));await w.do(()=>answer(good(confirmed())));
 assert.equal(w.page().work.late,null);assert.doesNotMatch(Object.values(sessionStorage).join(),new RegExp(B));
});
test('a booking that is answered late is told whenever its provider is opened again, until somebody looks at it',async t=>{
 const Q='77777777-7777-4777-8777-777777777777';let answer;const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:()=>new Promise(done=>{answer=done;}),['GET /marketplace/providers/'+Q]:good({...profile,providerId:Q,name:'Binu Das'})}});
 await start(w);await toCheck();await press(button(/^Book /));await w.do(p=>p.navigation.home());await w.do(p=>p.work.show({id:Q,name:'Binu Das'}));await w.do(()=>answer(good(confirmed())));
 assert.doesNotMatch(words(),/Show the booking/);await w.do(p=>p.navigation.home());await show(w);assert.match(words(),/Booked/);
 await w.do(p=>p.navigation.home());await show(w);await press(button('Show the booking'));assert.equal(w.page().work.visit.booking,B);
 await w.do(p=>p.navigation.home());await show(w);assert.doesNotMatch(words(),/Show the booking/);
});
test('a request that has ended is not called booked',async t=>{
 const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:good({...confirmed(),state:'DECLINED',actions:[]})}});await start(w);await toCheck();await press(button(/^Book /));
 const said=[...document.querySelectorAll('p')].filter(p=>/visually-hidden/.test(p.getAttribute('class')??'')).map(p=>p.textContent).join('');assert.match(said,/has ended/);assert.doesNotMatch(said,/Booked/);
});
test('the question of one account opens nothing for the next one',async t=>{
 let answer;const w=await visit(t,{session:IN,answers:{'POST /marketplace/enquiries':()=>new Promise(done=>{answer=done;})}});await show(w);await press(button('Ask a question'));
 await w.become(signedInAs(OTHER));await w.do(()=>answer(good({id:E})));
 assert.equal(w.level(),'provider');assert.doesNotMatch(Object.values(sessionStorage).join(),new RegExp(E));
});
test('what one account still wants to send is not sent as another one',async t=>{
 const w=await visit(t,{session:IN}),mine=w.services().by(ME);await w.become(signedInAs(OTHER));
 const told=await mine.hold({requestId:'r',offeringId:O,startsAt:TEN,adult:true,personName:'Meena'});
 assert.equal(told.ok,false);assert.match(told.words,/Sign in/i);assert.equal(holds(w).length,0);
});
test('a time that has to be held again after a change of account is not asked for as the next one',async t=>{
 let answer;const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:()=>new Promise(done=>{answer=done;})}});await start(w);await toCheck();await press(button(/^Book /));
 await w.become(signedInAs(OTHER));await w.do(()=>answer(refuse('CHANGED_MEANWHILE','x')));
 assert.equal(holds(w).length,1,'it went out as somebody else');
});
test('a late booking that opens by itself has been seen and is not told again',async t=>{
 let answer;const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:()=>new Promise(done=>{answer=done;})}});await start(w);await toCheck();await press(button(/^Book /));
 await w.do(p=>p.navigation.home());await start(w);await w.do(()=>answer(good(confirmed())));
 assert.equal(w.page().work.visit.booking,B);await w.do(p=>p.navigation.back());assert.equal(w.level(),'provider');assert.doesNotMatch(words(),/Show the booking/);
});
test('a booking that was answered late is not shown to anybody once the session has ended, and is there again for its own person',async t=>{
 let answer;const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:()=>new Promise(done=>{answer=done;})}});await start(w);await toCheck();await press(button(/^Book /));
 await w.do(p=>p.navigation.back());await w.do(()=>answer(good(confirmed())));assert.match(words(),/Show the booking/);
 await w.become(OUT);assert.doesNotMatch(words(),/Show the booking|Booked/);await w.become(IN);assert.match(words(),/Show the booking/);
});
test('a late booking is also told above the steps of the next one with the same provider',async t=>{
 let answer;const w=await visit(t,{session:IN,places:HOME,answers:{[CONFIRM]:()=>new Promise(done=>{answer=done;})}});await start(w);await toCheck();await press(button(/^Book /));
 await w.do(p=>p.navigation.home());await w.do(()=>answer(good(confirmed())));
 await start(w,{startsAt:ELEVEN});assert.equal(w.level(),'booking');assert.match(words(),/Step 2 of 3/);
 await press(button('Show the booking'));assert.equal(w.page().work.visit.booking,B);
});
test('a provider who has left leads to others from the booking steps too, and the search stays',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await w.open();await press(button('Plumber'));
 w.routes['GET /marketplace/providers/'+P]=refuse('NO_SUCH_PROVIDER','There is no such provider',404);await start(w);
 assert.equal(w.level(),'booking');assert.match(words(),/This provider isn't available now/);assert.equal(buttons('Try again').length,0);
 const asked=w.questions('POST /marketplace/providers/search').length;await press(buttons('Look for others').at(-1));
 assert.equal(w.level(),'services');for(const q of w.questions('POST /marketplace/providers/search').slice(asked))assert.equal(q.body.category,'PLUMBER');assert.match(words(),/Around the middle of the map/);
});
test('"Booked" is gone from the page of the next provider',async t=>{
 const w=await visit(t,{session:IN,places:HOME});await start(w);await toCheck();await press(button(/^Book /));
 const said=()=>[...document.querySelectorAll('p')].filter(p=>/visually-hidden/.test(p.getAttribute('class')??'')).map(p=>p.textContent).join('');assert.match(said(),/Booked/);
 await show(w);assert.doesNotMatch(said(),/Booked/);
});
test('choosing a point on the map keeps the focus: at the question first, then at the step',async t=>{
 const w=await visit(t,{session:IN,places:HOME,answers:{'GET /reverse':{status:500,body:{}}}});await start(w);
 await press(button('Choose a point on the map'));assert.equal(document.activeElement.getAttribute('class'),'service-aim');
 await press(button('Use the middle of the map'));assert.equal(document.activeElement.localName,'h2');
});
test('for a booking that is there nothing is said about what was typed',async t=>{
 const w=await visit(t,{session:IN});await w.do(p=>p.work.book({booking:B}));await w.become(OUT);
 assert.match(words(),/Sign in to go on\./);assert.doesNotMatch(words(),/What you typed/);
});
test('the addresses of the photos are asked for again before they end',async t=>{
 const photos='GET /marketplace/providers/'+P+'/photos',w=await visit(t,{session:IN,answers:{[photos]:good([{id:'f',url:'https://files.test/1'}])}});
 t.mock.timers.enable({apis:['setTimeout']});await w.do(p=>p.work.show({id:P,name:'Asha Rao'})).catch(()=>{});
 t.mock.timers.tick(14*60_000);t.mock.timers.reset();await settle();
 assert.equal(w.questions(photos).length,2);
});
