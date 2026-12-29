import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {metres}=await import('../../apps/web/src/earth.ts');
const {placeHeading,distanceText,addressLine}=await import('../../apps/web/src/search/results.ts');
const {searchOptions,entered,meant}=await import('../../apps/web/src/search/choices.ts'),{detailRows,featurePoint}=await import('../../apps/web/src/search/details.ts');
const {createTypeahead,roughly}=await import('../../apps/web/src/search/typeahead.ts');
const {textSearch}=await import('../../apps/web/src/search/text-search.ts');
const {COPY}=await import('../../apps/web/src/shell/copy.ts');
const {levelFor}=await import('../../apps/web/src/shell/navigation.ts');

const suggestion=(kind,id,label)=>({kind,id,label,secondary:'Bengaluru',category:kind==='place'?'amenity:cafe':'',group:kind==='place'?'food':'other',point:[77,12],match:'exact'});
const recent=[{text:'mg road'},{text:'Cafe',place:{id:'osm:node:1',label:'Cafe',secondary:'MG Road'}}];
const found=[suggestion('place','osm:node:7','Cafe'),suggestion('coordinate','lonlat:77,12','77, 12'),suggestion('pin_code','pin:560001','560001')];
test('an empty field offers recent searches only; text offers coordinates, PIN codes and places, never the server\'s coordinate',()=>{
 assert.deepEqual(searchOptions('  ',recent,found).map(o=>[o.group,o.label,o.secondary,o.choice.type]),[['Recent','mg road','Search again','recent'],['Recent','Cafe','MG Road','recent']]);
 assert.deepEqual(searchOptions('ca',recent,found).map(o=>[o.group,o.id,o.choice]),[['PIN codes','pin_code:pin:560001',{type:'pin',code:'560001'}],['Places','place:osm:node:7',{type:'place',id:'osm:node:7',kind:{category:'amenity:cafe',group:'food'}}]]);
 assert.deepEqual(searchOptions('ca',recent,found,[77,12.01]).map(o=>[o.mark,o.metres&&Math.round(o.metres)]),[[null,undefined],['food',1112]]);
 const both=searchOptions('10, 20',recent,[]);
 assert.deepEqual(both.map(o=>[o.group,o.choice.reading.query]),[['Coordinates','lonlat:20,10'],['Coordinates','lonlat:10,20']]);
 assert.equal(new Set(both.map(o=>o.id)).size,2);
 assert.deepEqual(searchOptions('',[],found),[]);
});
test('without type-ahead typing sends nothing, and Enter still has a search to run',t=>{
 t.mock.timers.enable({apis:['setTimeout']});
 const ahead=createTypeahead({available:false,ask:()=>assert.fail('asked'),onChange:s=>assert.deepEqual(s.items,[])});
 ahead.type('cafe',[77,12]);t.mock.timers.tick(1000);
 assert.deepEqual(entered('cafe'),{query:'cafe'});
});
test('Enter sends the one reading of a coordinate, asks between two, and leaves a prefix and words as typed',()=>{
 assert.deepEqual(entered('12.97, 77.59'),{query:'lonlat:77.59,12.97'});
 assert.deepEqual(entered('10, 20').ask.map(r=>r.order),['latlon','lonlat']);
 assert.deepEqual(entered('latlon:12.97,77.59'),{query:'latlon:12.97,77.59'});
 assert.deepEqual(entered('560001'),{query:'560001'});
});
test('a search tells where the map is to one decimal only, or nothing',()=>{
 assert.deepEqual(roughly([77.59456,12.97163]),{lon:'77.6',lat:'13.0'});assert.deepEqual(roughly(null),{});
});
test('where no name is spelled as typed the list says so; one exact name among them keeps the plain heading',()=>{
 const near=id=>({...suggestion('place',id,'Keerthi Redezvour'),match:'near'}),heading=items=>searchOptions('keerthi rendezvous',[],items).at(-1).group;
 assert.match(heading([near('osm:node:1'),near('osm:node:2')]),/^Nothing is spelled exactly like that/);
 assert.equal(heading([near('osm:node:1'),suggestion('place','osm:node:3','Cafe')]),'Places');
});
test('Enter opens a place at once only when the first is called exactly that, and no other is',()=>{
 const of=(...labels)=>searchOptions('x',[],labels.map((label,i)=>suggestion('place','osm:node:'+(i+1),label)));
 assert.equal(meant('cubbon  PARK',of('Cubbon Park','Cubbon Park Road'))?.label,'Cubbon Park');
 for(const [typed,labels] of [['cubbon park',['Cubbon Park','Cubbon Park']],['cubbon park',['Cubbon Park Road','Cubbon Park']],['cubbon',['Cubbon Park']],['  ',['Cubbon Park']]])assert.equal(meant(typed,of(...labels)),null,typed);
});
test('details are rows of text, with a link only for a dialled number and a plain https address',()=>{
 assert.deepEqual(detailRows(),[]);
 const rows=detailRows({operator:'Op',opening_hours:'Mo-Fr 09:00-18:00; Sa off',phone:'+91 (80) 1234-5678',website:'https://example.in/menu?a=1',wheelchair:'limited',cuisine:'south_indian;coffee_shop',brand:'B'});
 assert.deepEqual(rows.map(r=>[r.term,r.lines,r.href]),[['Opening hours',['Mo-Fr 09:00-18:00','Sa off'],undefined],['Phone',['+91 (80) 1234-5678'],'tel:+918012345678'],['Website',['example.in'],'https://example.in/menu?a=1'],['Wheelchair access',['Limited wheelchair access'],undefined],['Cuisine',['south indian, coffee shop'],undefined],['Brand',['B'],undefined],['Operator',['Op'],undefined]]);
 const hostile='<img src=x onerror=alert(1)>';
 for(const website of ['javascript:alert(1)','JAVASCRIPT:alert(1)','data:text/html,x','http://example.in','https://user:pass@example.in','https:example.in','//example.in',' https://example.in','not an address']){
  const [row]=detailRows({website});assert.equal(row.href,undefined,website);assert.deepEqual(row.lines,[website]);
 }
 for(const row of detailRows({opening_hours:hostile,brand:hostile,operator:hostile,cuisine:hostile,wheelchair:'__proto__'})){assert.equal(row.href,undefined);assert.equal(typeof row.lines[0],'string');}
 assert.equal(detailRows({phone:'javascript:alert(1)'})[0].href,'tel:1');
});
test('distances are said in metres or kilometres',()=>{
 assert.ok(Math.abs(metres([0,0],[0,1])-111195)<10);
 assert.deepEqual([0,454,994,996,1234,99940,99960,250400].map(distanceText),['10 m','450 m','990 m','1.0 km','1.2 km','99.9 km','100 km','250 km']);
});
test('a feature is placed at the middle of its shape, and its address is one line',()=>{
 assert.deepEqual(featurePoint({geometry:{type:'Point',coordinates:[77,12]}}),[77,12]);
 assert.deepEqual(featurePoint({geometry:{type:'LineString',coordinates:[[77,12],[78,13]]}}),[77.5,12.5]);
 assert.equal(featurePoint({geometry:null}),null);
 assert.equal(addressLine({'addr:state':'Karnataka','addr:street':'MG Road','addr:postcode':'560001'}),'MG Road, Karnataka');
 assert.equal(addressLine({}),'State unknown');
});
test('a link opens the level of what it selected; a search result is a place',()=>{
 assert.deepEqual([undefined,{},{search:{}},{pin:{}},{tile:{}},{tile:{},search:{}},{pin:{},search:{}}].map(levelFor),['home','home','place','pin-code','place','place','pin-code']);
});

test('a card is headed by the name alone, with the rest of the label as its address',()=>{
 const of=(name,text)=>placeHeading({name,label:{text}});
 assert.deepEqual(of('Cubbon Park','Cubbon Park, Bengaluru, India'),{title:'Cubbon Park',where:'Bengaluru, India'});
 // A label that does not start with the name is shown whole; nothing is guessed.
 assert.deepEqual(of('Park','Parkside, Bengaluru'),{title:'Parkside, Bengaluru',where:''});
 assert.deepEqual(of(null,'12, MG Road'),{title:'12, MG Road',where:''});
});
test('a PIN is still found while search is down, words are not, and the postal service is asked for nothing else',async t=>{
 t.mock.method(console,'info',()=>{});
 const json=(status,value)=>new Response(JSON.stringify(value),{status,headers:{'Content-Type':'application/json'}}),down=()=>json(503,{error:{code:'SEARCH_UNAVAILABLE'}});
 const asked=[],release=(search,postal)=>({fetch:async(service,suffix)=>{asked.push([service,suffix.split('?')[0]]);return service==='search'?search():postal();}});
 const run=(q,client,postal=true)=>{asked.length=0;return textSearch(q,new URLSearchParams({q}),new AbortController().signal,client,postal);};
 const code={postal_code:'560001'},never=()=>assert.fail('postal asked');
 assert.deepEqual(await run('PIN: 560001',release(down,()=>json(200,code))),{kind:'pin',postal:code});
 assert.deepEqual(asked,[['search','search'],['postal','560001']]);
 // A search that answers is the answer.
 assert.deepEqual(await run('560001',release(()=>json(200,{kind:'pin',postal:code}),never)),{kind:'pin',postal:code});
 await assert.rejects(run('cafe',release(down,never)));
 await assert.rejects(run('560001',release(down,never),false));
 // The postal service's own answer is told, not that search is down.
 await assert.rejects(run('560001',release(down,()=>json(404,{error:{code:'UNKNOWN_POSTAL_CODE'}}))),{message:COPY.postal.unknown});
 // Search has answered that there is no such PIN: nothing is left to ask.
 await assert.rejects(run('999999',release(()=>json(404,{error:{code:'UNKNOWN_POSTAL_CODE'}}),never)),{message:COPY.postal.unknown});
 assert.deepEqual(asked,[['search','search']]);
 // A search the visitor gave up asks nothing more.
 const stopped=new AbortController();stopped.abort();
 await assert.rejects(textSearch('560001',new URLSearchParams({q:'560001'}),stopped.signal,release(down,never),true),{name:'AbortError'});
});
