import {test} from 'node:test';
import assert from 'node:assert/strict';
import {field,type} from './live.mjs';
import {BY_CARD} from '../../apps/web/src/map/camera.ts';
import {B,button,buttons,card,confirmed,door,E,good,ME,NOW,O,OTHER,P,press,refuse,signedInAs,TEN,visit,words} from './services-world.mjs';

const plumbers=async w=>{await w.open();await press(button('Plumber'));};
test('S-161 the services open with their filters and kinds, and nothing is searched before somebody says what for',async t=>{
 const w=await visit(t);
 assert.equal(w.asked.length,0);
 await w.open();
 assert.match(words(),/Say above what you need/);assert.ok(button('Plumber')&&button('Yoga'));
 assert.equal(w.questions('POST /marketplace/providers/search').length,0);
 await press(button('Plumber'));
 const [ask]=w.questions('POST /marketplace/providers/search');
 assert.deepEqual(ask.body,{category:'PLUMBER',lat:12.97,lon:77.59});
 // Where somebody looks stands in no address, and a visitor sends nothing that says who they are.
 assert.deepEqual(ask.query,{});assert.equal(ask.options.credentials,'omit');assert.equal(ask.options.headers['X-CSRF-Token'],undefined);
 assert.match(words(),/Asha Rao/);
});
test('S-161 what the list shows is on the map in place of the copy, and goes with the list',async t=>{
 const w=await visit(t);await w.open();
 assert.equal(w.page().work.live,null);
 await press(button('Plumber'));
 assert.deepEqual(w.page().work.live.map(p=>[p.id,p.name,p.point]),[[P,'Asha Rao',[77.605,12.975]]]);
 await w.do(p=>p.navigation.home());
 assert.equal(w.page().work.live,null);
});
test('S-161 a moved map asks around its new middle, and what was found stays until the answer',async t=>{
 const w=await visit(t);await plumbers(w);
 let answer;w.routes['POST /marketplace/providers/search']=()=>new Promise(done=>{answer=done;});
 await w.move(13.05,77.6);
 assert.deepEqual(w.questions('POST /marketplace/providers/search').at(-1).body,{category:'PLUMBER',lat:13.05,lon:77.6});
 assert.match(words(),/Asha Rao/);
 answer(good({providers:[{...card,providerId:OTHER,name:'Binu Das'}]}));await w.do(()=>{});
 assert.match(words(),/Binu Das/);assert.doesNotMatch(words(),/Asha Rao/);
});
test('a card that is open moves the map without changing the list behind it',async t=>{
 const w=await visit(t);await plumbers(w);const before=w.questions('POST /marketplace/providers/search').length;
 // The card brings its own pin into sight, and the sheet takes and gives back room.
 await w.do(p=>p.work.show({id:P,name:'Asha Rao'}));await w.move(13.2,77.7,BY_CARD);await w.move(13.21,77.7,{makingRoom:true});
 assert.equal(w.questions('POST /marketplace/providers/search').length,before);
 await w.do(p=>p.navigation.back());await w.move(13.2,77.7,{makingRoom:true});
 assert.equal(w.level(),'services');assert.equal(w.questions('POST /marketplace/providers/search').length,before);
 // What the visitor moved while the card was open counts when they come back.
 await w.do(p=>p.work.show({id:P,name:'Asha Rao'}));await w.move(13.3,77.7);
 assert.equal(w.questions('POST /marketplace/providers/search').length,before);
 await w.do(p=>p.navigation.back());
 assert.deepEqual(w.questions('POST /marketplace/providers/search').slice(before).map(a=>a.body.lat),[13.3]);
});
test('S-161 providers who all lie outside the map bring the first one into sight, once for each question, and that asks nothing new',async t=>{
 const far=(providerId,lon)=>({...card,providerId,lon}),w=await visit(t,{answers:{'POST /marketplace/providers/search':good({providers:[far(P,78.2),far(OTHER,78.4)]})}});
 await plumbers(w);
 assert.deepEqual(w.eased.map(([to])=>to),[[78.2,12.975]]);
 const asked=w.questions('POST /marketplace/providers/search').length;
 await w.move(12.975,78.2,w.eased[0][1]);assert.equal(w.questions('POST /marketplace/providers/search').length,asked);
 // The visitor's own move asks, and the map stays where the visitor put it.
 await w.move(13.4,77.1);assert.equal(w.questions('POST /marketplace/providers/search').length,asked+1);assert.equal(w.eased.length,1);
 w.routes['POST /marketplace/providers/search']=good({providers:[far(P,78.2),far(OTHER,77.6)]});
 await w.do(p=>p.navigation.home());await w.open();assert.equal(w.eased.length,1,'one of them is in sight');
});
test('typed words are asked once, after the last letter, and an older answer never replaces a newer one',async t=>{
 const w=await visit(t);await w.open();
 t.mock.timers.enable({apis:['setTimeout']});
 const box=field(/search|need|service/i);await type(box,'ta');await type(box,'tap');
 assert.equal(w.questions('POST /marketplace/providers/search').length,0);
 t.mock.timers.tick(399);await w.do(()=>{});assert.equal(w.questions('POST /marketplace/providers/search').length,0);
 t.mock.timers.tick(1);await w.do(()=>{});
 assert.deepEqual(w.questions('POST /marketplace/providers/search').map(q=>q.body.words),['tap']);
 // Two questions are on their way; the first one is answered last.
 const waits=[];w.routes['POST /marketplace/providers/search']=()=>new Promise(done=>waits.push(done));
 await w.move(13.1,77.6);await w.move(13.3,77.6);assert.equal(waits.length,2);
 waits[1](good({providers:[{...card,name:'Newer'}]}));await w.do(()=>{});waits[0](good({providers:[{...card,name:'Older'}]}));await w.do(()=>{});
 assert.match(words(),/Newer/);assert.doesNotMatch(words(),/Older/);
});
test('S-167 a door that is down says so in plain words, the copy stays on the map, and trying again works',async t=>{
 const w=await visit(t,{answers:{'POST /marketplace/providers/search':door(503,'SERVICES_UNAVAILABLE')}});await plumbers(w);
 assert.match(words(),/Services aren't available right now. The map still works/);assert.doesNotMatch(words(),/not for a visitor|SERVICES_UNAVAILABLE/);
 assert.equal(w.page().work.live,null);
 w.routes['POST /marketplace/providers/search']=good({providers:[card]});
 await press(button('Try again'));
 assert.match(words(),/Asha Rao/);assert.doesNotMatch(words(),/aren't available/);
});
test('an answer that cannot be read is not drawn: it says so instead',async t=>{
 const w=await visit(t,{answers:{'POST /marketplace/providers/search':good({providers:[{...card,name:7}]})}});await plumbers(w);
 assert.match(words(),/We couldn't read the answer/);
});
test('nobody found: the way on is offered, and only somebody signed in can leave a wish',async t=>{
 const none=good({providers:[],hint:{nobodyHere:true,loosen:[{filter:'DISTANCE',providers:2}]}});
 const w=await visit(t,{answers:{'POST /marketplace/providers/search':none}});await plumbers(w);
 assert.match(words(),/Nobody offers this around here yet/);assert.ok(button('Show any distance (2)'));assert.equal(buttons('I would like this service here').length,0);
 await w.become(signedInAs(ME));w.routes['POST /marketplace/service-wishes']=good(null);
 await press(button('I would like this service here'));
 assert.deepEqual(w.questions('POST /marketplace/service-wishes')[0].body,{categoryCode:'PLUMBER',lat:12.97,lon:77.59});
 assert.match(words(),/We will look for providers here/);
});
test('the next page follows under the first, and nobody is there twice',async t=>{
 const w=await visit(t,{answers:{'POST /marketplace/providers/search':body=>good(body.after?{providers:[card,{...card,providerId:OTHER,name:'Binu Das'}]}:{providers:[card],after:'x'})}});await plumbers(w);
 await press(button('Show more'));
 assert.equal(words().match(/Asha Rao/g).length,1);assert.match(words(),/Binu Das/);assert.equal(buttons('Show more').length,0);
 assert.equal(w.page().work.live.length,2);
});
test('S-242 a provider who turns out to have left goes from the list and its pins',async t=>{
 const w=await visit(t,{answers:{'POST /marketplace/providers/search':good({providers:[card,{...card,providerId:OTHER,name:'Binu Das'}]}),['GET /marketplace/providers/'+P]:refuse('NO_SUCH_PROVIDER','There is no such provider',404)}});await plumbers(w);
 await w.do(p=>p.work.show({id:P,name:'Asha Rao'}));assert.match(words(),/isn't available now/);await w.do(p=>p.navigation.back());
 assert.doesNotMatch(words(),/Asha Rao/);assert.deepEqual(w.page().work.live.map(p=>p.id),[OTHER]);
});
test('where the only provider has left, the server is asked again and says what to do next',async t=>{
 const w=await visit(t,{answers:{['GET /marketplace/providers/'+P]:refuse('NO_SUCH_PROVIDER','There is no such provider',404)}});await plumbers(w);const before=w.questions('POST /marketplace/providers/search').length;
 w.routes['POST /marketplace/providers/search']=good({total:0,providers:[],hint:{action:'LEAVE_A_WISH',words:'Nobody near you yet'}});
 await w.do(p=>p.work.show({id:P,name:'Asha Rao'}));await w.do(p=>p.navigation.back());
 assert.equal(w.questions('POST /marketplace/providers/search').length,before+1);assert.match(words(),/Nobody fits all of this/);
});
test('Back leads to the list also where a provider was open before it',async t=>{
 const w=await visit(t,{start:{provider:P}});assert.equal(w.level(),'provider');await plumbers(w);assert.equal(w.level(),'services');
 await press(button(/^Asha Rao/));assert.equal(w.level(),'provider');await w.do(p=>p.navigation.back());assert.equal(w.level(),'services');
});
test('trying again shows at once that it is being asked',async t=>{
 const w=await visit(t,{answers:{'POST /marketplace/providers/search':door(503,'SERVICES_UNAVAILABLE')}});await plumbers(w);
 w.routes['POST /marketplace/providers/search']=()=>new Promise(()=>{});await press(button('Try again'));
 assert.equal(buttons('Try again').length,0);assert.match(words(),/Searching|Looking/i);
});
test('the bookings of one account are gone at once when another one is signed in',async t=>{
 const line={id:B,state:'CONFIRMED',serviceName:'Tap repair',providerName:'Asha Rao',startsAt:TEN,timeZone:'Asia/Kolkata'};
 const w=await visit(t,{session:signedInAs(ME),answers:{'GET /marketplace/bookings':good({bookings:[line],more:false})}});await w.open();assert.match(words(),/Tap repair/);
 w.routes['GET /marketplace/bookings']=()=>new Promise(()=>{});await w.become(signedInAs(OTHER));
 assert.doesNotMatch(words(),/Tap repair/);
});
test('S-166 a question asked before booking is found again, with what is new in it',async t=>{
 const chats=[{sessionType:'SERVICE_ENQUIRY',referenceId:E,otherName:'Asha Rao',otherPart:'PROVIDER',at:NOW,unread:2},{sessionType:'ORDER',referenceId:B,otherName:'Rider',otherPart:'RIDER',at:NOW,unread:1},
  // Asked by a customer of somebody who offers services themself. That belongs in the app.
  {sessionType:'SERVICE_ENQUIRY',referenceId:B,otherName:'Kiran',otherPart:'CUSTOMER',at:NOW,unread:1}];
 const w=await visit(t,{session:signedInAs(ME),answers:{'GET /chat/inbox':good({chatsWithUnread:2,hasMore:false,chats}),'POST /chat/sessions':refuse('SESSION_CLOSED','This chat is closed')}});await w.open();
 assert.match(words(),/Your questions Asha Rao.*New messages: 2/);assert.doesNotMatch(words(),/Rider|Kiran|Your bookings/);
 await press(button(/^Asha Rao/));
 assert.equal(w.page().work.visit.name,'Asha Rao');
 assert.equal(w.level(),'booking');assert.deepEqual(w.questions('POST /chat/sessions')[0].body,{sessionType:'SERVICE_ENQUIRY',referenceId:E});
});
test('S-166 the own bookings are there with the number of new messages, and lead to the booking',async t=>{
 const line={id:B,state:'CONFIRMED',serviceName:'Tap repair',providerName:'Asha Rao',startsAt:TEN,timeZone:'Asia/Kolkata'};
 const w=await visit(t,{session:signedInAs(ME),answers:{'GET /marketplace/bookings':good({bookings:[line],more:false}),'GET /chat/inbox':good({chatsWithUnread:1,hasMore:false,chats:[{sessionType:'SERVICE_BOOKING',referenceId:B,unread:3}]})}});
 await w.open();
 assert.match(words(),/Your bookings Tap repair ?Asha Rao, Tue 5 Jan, 10:00 New messages: 3/);
 await press(button(/^Tap repair/));
 assert.equal(w.level(),'booking');assert.equal(w.questions('GET /marketplace/bookings/'+B).length,1);
 // It names no provider, so none is asked for.
 assert.equal(w.questions('GET /marketplace/providers/').length,0);
});
test('a visitor who is not signed in is asked for nothing that belongs to an account',async t=>{
 const w=await visit(t);await plumbers(w);
 assert.deepEqual([...new Set(w.asked.map(a=>a.key))].sort(),['GET /marketplace/categories','POST /marketplace/providers/search']);
});
