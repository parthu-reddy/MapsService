// What the page does before and around the services screens: their code may not come, and the sheet must not cover the pin.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
import {act,button,component,createElement,mount,press,settle,words} from './live.mjs';
import {uncovered} from '../../apps/web/src/map/camera.ts';
import {HOME,navigate} from '../../apps/web/src/shell/navigation.ts';

let lost=true,asked=0;
registerHooks({resolve(s,c,next){if(s==='./ServicesLevel'&&c.parentURL?.endsWith('LazyServices.tsx')){asked++;return lost?{url:'data:text/javascript,throw Error("lost on the way")//'+asked,shortCircuit:true}:{url:'data:text/javascript,export const ServicesLevel=()=>"the services"',shortCircuit:true};}return next(s,c);}});
const {ServicesLevel}=await component('services/LazyServices.tsx'),{useKeepInSight}=await component('shell/useKeepInSight.ts'),{useLinkedPlace}=await component('map/useLinkedPlace.ts');

test('S-230 services screens that do not load say so and can be asked for again; the map beside them stays',async t=>{
 t.mock.method(console,'info',()=>{});t.mock.method(console,'error',()=>{});
 assert.equal(asked,0,'they load before somebody opens them');
 const page=await mount(()=>createElement('main',null,createElement('p',null,'the map'),createElement(ServicesLevel,{})),{});t.after(page.end);
 assert.match(words(),/the map/);assert.match(words(),/Services could not be loaded/);
 lost=false;await press(button('Retry loading'));
 assert.match(words(),/the map.*the services/);assert.doesNotMatch(words(),/could not be loaded/);
});

const HEIGHT=800;
/** A phone of 400 by 800, whose sheet takes the lower half. `y` is where the pin lies on the screen. */
async function opened(t,y,{wide=false,x=200}={}){
 const eased=[],frames=[],map={project:()=>({x,y}),easeTo:(to,data)=>{assert.ok(uncovered(data),'it would pass for a move of the visitor');eased.push(to.center);}};
 Object.assign(window,{innerHeight:HEIGHT});t.mock.method(window,'matchMedia',()=>({matches:wide,addEventListener(){},removeEventListener(){}}));
 t.mock.method(globalThis,'requestAnimationFrame',run=>frames.push(run));
 const page=await mount(({at,pin})=>{useKeepInSight(map,at,pin);return null;},{at:[77.6,12.9],pin:'a'});t.after(page.end);
 const rest=async()=>{await act(async()=>{while(frames.length)frames.shift()();});await settle();};
 await rest();
 return {eased,page,rest};
}
test('S-228 a provider opens on a half sheet, and a pin that the sheet would cover moves above it, once',async t=>{
 const provider=navigate(navigate(HOME,{type:'open',level:'services'}),{type:'open',level:'provider'});
 assert.equal(provider.detent,'half');
 // Pulling the sheet up shows more of the same card, and booking opens at full height.
 assert.deepEqual(navigate(provider,{type:'detent',detent:'full'}),{...provider,detent:'full'});
 assert.equal(navigate(provider,{type:'open',level:'booking'}).detent,'full');
 const {eased,page,rest}=await opened(t,600);assert.deepEqual(eased,[[77.6,12.9]]);
 await page.draw({at:[77.6,12.9],pin:'a'});await rest();assert.equal(eased.length,1);
 await page.draw({at:[77.7,12.9],pin:'b'});await rest();assert.equal(eased.length,2);
});
test('S-228 a pin that can be seen stays where it is, and beside a card only its left part counts',async t=>{
 assert.deepEqual((await opened(t,200)).eased,[]);
 assert.deepEqual((await opened(t,600,{wide:true,x:900})).eased,[]);
 assert.equal((await opened(t,200,{wide:true,x:100})).eased.length,1);
});
test('S-246 a link to an open place that is ours by now is asked for once and hands over our place; a late answer after leaving does not',async t=>{
 const ours={id:'p',name:'Asha Clinic',point:[77.6,12.9]},found=[],asked=[],find=async id=>{asked.push(id);return id==='osm:node:1'?ours:null;};
 const page=await mount(({wanted})=>{useLinkedPlace(wanted,place=>found.push(place),find);return null;},{wanted:'osm:node:1'});await settle();
 await page.draw({wanted:'osm:node:1'});await settle();
 assert.deepEqual([asked,found],[['osm:node:1'],[ours]]);await page.end();
 let answer;const gone=await mount(()=>{useLinkedPlace('osm:node:2',place=>found.push(place),slow);return null;},{});await gone.end();answer(ours);await settle();assert.equal(found.length,1);
 function slow(){return new Promise(done=>{answer=done;});}
});
