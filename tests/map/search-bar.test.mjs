import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readdir} from 'node:fs/promises';
import {component,createElement,draw,source} from './render.mjs';
const {SearchBar}=await component('search/SearchBar.tsx'),{savedRows}=await component('search/your-places.ts'),{SessionProvider}=await component('Session.tsx');
const nothing=()=>{},props={map:null,countrySearch:true,available:true,suggest:true,privateContent:false,postalBoundaries:true,wide:false,open:false,covered:false,onOpen:nothing,onClose:nothing,shown:null,origin:()=>null,onPlace:nothing,onDrop:nothing,onEndpoint:nothing,onWhatsHere:nothing,onPrivateFocus:nothing,onShowMap:nothing,onSaved:nothing,onSignIn:nothing,directions:{disabled:false,open:nothing},account:{attention:false,open:nothing}};
const bar=over=>draw(SessionProvider,{publicOnly:true,children:createElement(SearchBar,{...props,...over})});
const count=(html,pattern)=>html.match(pattern)?.length??0;

test('the bar is one field to type into, open or closed, and nothing else is called like it',()=>{
 for(const open of [false,true]){
  const html=bar({open});
  assert.equal(count(html,/<input/g),1,String(open));assert.equal(count(html,/role="combobox"/g),1);
  for(const [button] of html.matchAll(/<button[^>]*>/g))assert.doesNotMatch(button,/aria-label="Search/,button);
 }
});
test('only the bar and the stops of a route have a search field',async()=>{
 const files=(await readdir(new URL('../../apps/web/src/',import.meta.url),{recursive:true})).filter(f=>f.endsWith('.tsx')),using=[];
 for(const file of files){const n=count(await source(file),/<SearchField\b/g);if(n)using.push([file,n]);}
 assert.deepEqual(using.sort(),[['directions/StopField.tsx',1],['search/SearchBar.tsx',1]]);
});
test('the closed bar names what is shown; every icon in it has a name',()=>{
 assert.match(bar({shown:{text:'Cubbon Park',own:false}}),/value="Cubbon Park"/);
 for(const open of [false,true])for(const [button] of bar({open}).matchAll(/<button[^>]*>(?=<span aria-hidden|<svg)/g))assert.match(button,/aria-label="[^"]+"/);
});
const place=(id,kind,label)=>({id,kind,label}),home=place('1','home','12, Pai Layout'),work=place('2','work','Tech Park'),star=place('3','starred','Corner House');
test('Home and Work are first in an empty field, found by their kind or name after, and offered to a visitor without them',()=>{
 const kept={signedIn:true,state:{status:'ready',places:[home,work,star]},home,work},names=rows=>rows.map(r=>[r.label,r.secondary]);
 assert.deepEqual(names(savedRows('',kept)),[['Home','12, Pai Layout'],['Work','Tech Park']]);
 for(const typed of ['ho','HOME','layout'])assert.equal(savedRows(typed,kept).find(r=>r.kind==='home')?.place,home,typed);
 assert.deepEqual(names(savedRows('house',kept)),[['Corner House','Starred']]);assert.deepEqual(savedRows('ome',kept),[]);
 const offered=savedRows('',{signedIn:false,state:{status:'signed-out',places:[]}});
 assert.deepEqual(offered.map(r=>[r.id,r.place]),[['add:home',undefined]]);
 assert.deepEqual(savedRows('',{signedIn:true,state:{status:'loading',places:[]}}),[]);assert.deepEqual(savedRows('home',undefined),[]);
});

test('until the search code arrives the bar looks the same, takes no text it would lose, and opens at a press',async()=>{
 const {WaitingBar}=await component('search/LazySearchBar.tsx'),waiting=draw(WaitingBar,{...props,open:false,shown:{text:'Keerthi Redezvour',own:false},account:{attention:false,open(){}}}),real=bar({open:false,shown:{text:'Keerthi Redezvour',own:false},account:{attention:false,open(){}}});
 const parts=html=>[...html.matchAll(/(?:aria-label|placeholder|value|class|role)="([^"]*)"/g)].map(m=>m[0]);
 const field=html=>html.slice(0,html.indexOf('</nav>')).replace(/<section[\s\S]*?<\/section>/,'').replace(/<button type="button" aria-label="Clear search"[\s\S]*?<\/button>/,'').replace(/<div role="status"[\s\S]*?<\/div>/,'');
 assert.deepEqual(parts(field(waiting)),parts(field(real)));
 assert.match(waiting,/<input[^>]* readOnly=""/);assert.doesNotMatch(real,/readOnly/);
});
const mine={id:'00000000-0000-4000-8000-000000000001',kind:'SERVICE',name:'Ravi Repairs',categories:[],point:[77.6,12.97],time_zone:'Asia/Kolkata',hours:[],open_place_id:'osm:node:1'};
test('S-245 places that can be booked come first under "Book here", and a linked business has one line',async()=>{
 const {searchOptions,meant}=await component('search/choices.ts'),row=(id,label)=>({kind:'place',id,label,secondary:'',category:'',group:'shops',point:[77.6,12.97],match:'exact'});
 const options=searchOptions('ravi',[],[row('osm:node:1','Ravi Repairs'),row('osm:node:2','Ravi Stores')],[77.6,12.97],[mine]);
 assert.deepEqual(options.map(o=>[o.group,o.label,o.choice.type]),[['Book here','Ravi Repairs','ours'],['Places','Ravi Stores','place']]);
 assert.equal(meant('ravi repairs',options),options[0]);
 assert.deepEqual(searchOptions('ravi',[],[row('osm:node:1','Ravi Repairs')]).map(o=>o.group),['Places']);
});
test('S-247 the words "Book here" stand with our places in the results and in the list for the keyboard, before the others',async()=>{
 const {BookHere}=await component('search/BookHere.tsx'),{InThisView}=await component('shell/InThisView.tsx');
 const found=draw(BookHere,{places:[mine],from:{point:[77.6,12.98],said:'from you'},onOpen:nothing});
 assert.match(found,/<h3[^>]*>Book here<\/h3><ul[^>]*aria-label="Book here"/);assert.match(found,/Ravi Repairs/);assert.match(found,/1\.1 km<span class="visually-hidden"> from you/);
 assert.equal(draw(BookHere,{places:[],from:null,onOpen:nothing}),'');
 const list=draw(InThisView,{ready:true,browse:nothing,items:[],inspect:nothing,places:[{id:'osm:node:2',label:'Ravi Stores',secondary:'',category:'',group:'shops',point:[77.6,12.97]}],onPlace:nothing,ours:[mine],onOurs:nothing});
 assert.match(list,/Ravi Repairs<small>Book here<\/small>[\s\S]*Ravi Stores<small>Shop<\/small>/);
});
