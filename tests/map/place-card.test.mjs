import {test} from 'node:test';
import assert from 'node:assert/strict';
import {component,createElement,draw,source} from './render.mjs';
const {PlaceFace,awayText}=await component('shell/PlaceFace.tsx');
const from={point:[77.6,12.97],said:'from you',mine:true};
const face=over=>draw(PlaceFace,{kind:'Probably a residential property',point:[77.67,12.99],from,address:'16th Cross, Pai Layout',source:'From Overture Maps. Not checked by us.',onDirections:()=>{},actions:createElement('button',null,'Save'),...over});
const filled=html=>(html.match(/class="[^"]*\bfilled\b/g)??[]).length;

test('a card says what it is, how far, where, and who says so, with Directions as its one filled button',()=>{
 const html=face();
 assert.equal(filled(html),1);assert.match(html,/<button[^>]*class="filled"[^>]*aria-label="Directions to here"/);
 assert.match(html,/Probably a residential property · 7\.\d km from you/);assert.match(html,/16th Cross, Pai Layout/);assert.match(html,/aria-label="Copy address"/);assert.match(html,/Not checked by us/);
});
test('what is not known is left out, not filled in',()=>{
 const html=face({kind:'',point:null,address:'',onDirections:undefined});
 assert.equal(filled(html),0);assert.doesNotMatch(html,/place-about|Copy address/);
});
test('a distance is only ever from the visitor: the map has moved to the place by the time its card is read',()=>{
 assert.equal(awayText({...from,mine:false},[77.67,12.99]),'');assert.equal(awayText(from,[77.6001,12.97]),'10 m from you');assert.equal(awayText(null,[77,12]),'');
});
test('every card is made of that one face, and adds no filled button of its own',async()=>{
 for(const file of ['search/FoundPlaceCard.tsx','shell/PlaceCard.tsx','shell/WhatsHere.tsx']){
  const text=await source(file);
  assert.equal(text.match(/<PlaceFace\b/g)?.length,1,file);assert.doesNotMatch(text,/className="[^"]*filled|variant="(primary|filled)"/,file);
 }
 assert.match(await source('search/FoundPlaceCard.tsx'),/kind=\{kindWords\(/);
});
