import {test} from 'node:test';
import assert from 'node:assert/strict';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s==='../net/read-bounded'&&c.parentURL?.endsWith('/private-boundaries.ts')?s+'.ts':s,c);}});
const {boundaryPage,boundaryPoint,resourcePage}=await import('../../apps/web/src/map/private-boundaries.ts');
const id=n=>`00000000-0000-4000-8000-${String(n).padStart(12,'0')}`;
test('boundary summaries preserve every permitted identity without copying private document fields',()=>{
 for(const count of [0,1,19,20]){const items=Array.from({length:count},(_,i)=>({id:id(i+1),revision:1,document:{name:'private'}}));assert.deepEqual(boundaryPage({items}).items,items.map(({id,revision})=>({id,revision})));}
 assert.throws(()=>boundaryPage({items:Array.from({length:21},(_,i)=>({id:id(i+1),revision:1}))}));
 for(const items of [[{id:id(1),revision:0}],[{id:id(1),revision:1.5}],[{id:[id(1)],revision:1}],[{id:id(1),revision:1},{id:id(1),revision:2}],[{id:id(2),revision:1},{id:id(1),revision:1}],[{id:'../../private',revision:1}]])assert.throws(()=>boundaryPage({items}));
 assert.deepEqual(boundaryPage({items:[{id:id(2),revision:2}],next_after:id(2)},id(1)),{items:[{id:id(2),revision:2}],next_after:id(2)});
 for(const value of [{items:[],next_after:id(1)},{items:[{id:id(2),revision:1}],next_after:id(3)}])assert.throws(()=>boundaryPage(value,id(1)));
 assert.throws(()=>boundaryPage({items:[{id:id(1),revision:1}]},id(1)));
});
test('boundary lookup coordinates require exact finite geographic pairs',()=>{
 for(const point of [[-180,-90],[180,90],[77.603,12.977]])assert.deepEqual(boundaryPoint(point),point);
 for(const point of [[181,0],[0,91],[NaN,0],[0,Infinity],['77',12],[1,2,3],null])assert.throws(()=>boundaryPoint(point));
});

test('private content summaries are bounded, typed and exclude stored documents',()=>{
 const row={id:id(1),kind:'area',label:'<script>inert text</script> ಕನ್ನಡ',revision:2};
 assert.deepEqual(resourcePage({items:[{...row,geometry:'private',owner:'hidden'}],next_cursor:'opaque_page'}),{items:[row],next_cursor:'opaque_page'});
 for(const value of [{items:[row,row]},{items:[{...row,id:[row.id]}]},{items:[{...row,kind:'osm'}]},{items:[{...row,revision:0}]},{items:[{...row,label:'é'.repeat(8193)}]},{items:[row],next_cursor:'../other'},{items:[row],next_cursor:''},{items:Array.from({length:21},(_,i)=>({...row,id:id(i+1)}))}])assert.throws(()=>resourcePage(value));
});
