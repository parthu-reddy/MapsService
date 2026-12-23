import {test} from 'node:test';
import assert from 'node:assert/strict';
import {locationFix} from '../../apps/web/src/map/location.ts';
const now=1800000000000,position=(age=0,accuracy=10)=>({coords:{longitude:77.6,latitude:12.975,accuracy},timestamp:now-age});
test('location age and uncertainty inclusive boundaries, invalid platform fixes',()=>{
 for(const age of [-5000,0,29999,30000])for(const accuracy of [0,999,1000])assert.deepEqual(locationFix(position(age,accuracy),now).point,[77.6,12.975]);
 assert.deepEqual(locationFix({...position(),coords:{longitude:-180,latitude:-90,accuracy:10}},now).point,[-180,-90]);
 assert.deepEqual(locationFix({...position(),coords:{longitude:180,latitude:90,accuracy:10}},now).point,[180,90]);
 for(const p of [position(-5001),position(30001),position(0,1001),position(0,-1),position(0,NaN),{...position(),timestamp:NaN},{...position(),coords:{longitude:181,latitude:0,accuracy:0}},{...position(),coords:{longitude:0,latitude:91,accuracy:0}},{...position(),coords:{longitude:Infinity,latitude:0,accuracy:0}},{...position(),coords:{longitude:0,latitude:NaN,accuracy:0}}])assert.throws(()=>locationFix(p,now));
 assert.match(locationFix(position(2000,24.1),now).message,/±25 m, 2 s old/);
});
