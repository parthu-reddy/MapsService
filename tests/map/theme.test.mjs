import {test} from 'node:test';
import assert from 'node:assert/strict';
import {startTheme,paintPage} from '../../apps/web/src/map/theme.ts';
import {creditLabel} from '../../apps/web/src/map/credit.ts';

test('the page opens in the style of the link, else the remembered choice, else the system',()=>{
 const kept=new Map();globalThis.localStorage={getItem:k=>kept.get(k)??null,setItem:(k,v)=>kept.set(k,v)};
 assert.equal(startTheme('',true),'dark');assert.equal(startTheme('',false),'streets');
 assert.equal(startTheme('?style=dark',false),'dark');assert.equal(startTheme('?style=streets',true),'streets');
 assert.equal(startTheme('?lon=77.6',true),'dark');
 kept.set('maps.map-style.v1','dark');assert.equal(startTheme('',false),'dark');assert.equal(startTheme('?style=streets',false),'streets');
 delete globalThis.localStorage;
});
test('the page carries the dark tokens exactly while the shown style is dark',()=>{
 const classes=new Set(),bar=[];let styled=true;
 globalThis.document={documentElement:{classList:{toggle:(name,on)=>{on?classes.add(name):classes.delete(name);}}},querySelector:()=>({setAttribute:(_,value)=>bar.push(value)})};
 globalThis.getComputedStyle=()=>({getPropertyValue:()=>styled?classes.has('dark')?' night':' day':''});
 paintPage('dark');assert.deepEqual([...classes],['dark']);paintPage('streets');assert.deepEqual([...classes],[]);
 // The browser's bar takes the ground of the theme just painted, and keeps its own while no style has arrived.
 assert.deepEqual(bar,['night','day']);styled=false;paintPage('dark');assert.deepEqual(bar,['night','day']);
 delete globalThis.document;delete globalThis.getComputedStyle;
});
test('OpenStreetMap is named only where the full attribution names it',()=>{
 assert.equal(creditLabel('© OpenStreetMap contributors · ODbL'),'© OpenStreetMap');
 assert.equal(creditLabel('© OpenStreetMap contributors · ODbL | © Overture Maps Foundation'),'© OpenStreetMap · Overture');
 assert.equal(creditLabel('MapsService self-authored synthetic fixture; no actual India coverage'),'Map data');
 assert.equal(creditLabel('OpenStreetMap-shaped synthetic fixture'),'Map data');
 assert.equal(creditLabel(''),'Map data');
});
