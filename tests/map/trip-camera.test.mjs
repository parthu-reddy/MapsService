import test from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
// Only the sums are read here; the map and the page are not.
registerHooks({resolve:(name,context,next)=>['react','maplibre-gl','@labouffe/ui'].includes(name)?{url:'data:text/javascript,'+encodeURIComponent('const f=()=>{};export {f as useCallback,f as useEffect,f as useRef,f as useState,f as Marker,f as prefersReducedMotion};'),shortCircuit:true}:next(/^\.\.?\//.test(name)&&!/\.\w+$/.test(name)?name+'.ts':name,context)});
const {drivingSpace}=await import('../../apps/web/src/navigate/useTripCamera.ts');
/** Where the map puts the car: in the middle of what its padding leaves. */
const car=(height,above,below)=>{const {top,bottom}=drivingSpace(height,above,below);assert.ok(top>=0&&bottom>=0&&top+bottom<height);return (top+height-bottom)/2;};
test('the car is in the lower part of the map, and never behind the banner or the bar',()=>{
 assert.ok(car(660,130,560)>660*.55&&car(660,130,560)<660*.7);
 // Text of twice the size: a banner of half the screen and a high bar.
 for(const [height,above,below] of [[660,325,395],[660,200,390],[375,150,290],[660,130,560],[1000,0,1000],[660,430,600]]){const y=car(height,above,below);assert.ok(y>above&&y<=below-24,[height,above,below,y].join());}
 // No room at all between the two: the middle of the little that is left.
 assert.equal(car(660,400,420),410);
});
