import assert from 'node:assert/strict';
import {EventEmitter} from 'node:events';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {watchPageErrors} from '../../scripts/testing/page_errors.mjs';
const CUT='/maps.labouffe.in/api/v1/maps-session/session due to access control checks.';
// A page whose load runs `before` while the old page is still there and `after` once the new one has taken over.
function fake({at='https://maps.labouffe.in/',before=()=>{},after=()=>{},fails=false}={}){
 const page=new EventEmitter(),main={},say=message=>page.emit('pageerror',Error(message));
 page.url=()=>at;page.mainFrame=()=>main;page.say=say;
 page.goto=async()=>{before(say,page);if(fails)throw Error('no connection');page.emit('framenavigated',main);after(say);};
 return page;
}
test('a request that the visit cuts by loading again is counted, not an error',async()=>{
 const watch=watchPageErrors(fake({before:say=>say(CUT)}));await watch.goto('/');
 assert.deepEqual([watch.errors,watch.cut],[[],1]);
});
test('the same text is an error at every other time',async()=>{
 const page=fake({after:say=>say(CUT)}),watch=watchPageErrors(page);
 page.say(CUT);await watch.goto('/');page.say(CUT);
 assert.deepEqual([watch.errors,watch.cut],[[CUT,CUT,CUT],0]);
});
test('the first load leaves no page, so nothing is set aside',async()=>{
 const watch=watchPageErrors(fake({at:'about:blank',before:say=>say(CUT)}));await watch.goto('/');
 assert.deepEqual([watch.errors,watch.cut],[[CUT],0]);
});
test('any other error is one, also while the visit loads again',async()=>{
 const other=['Load failed','x is undefined','due to access control checks. Then more'],watch=watchPageErrors(fake({before:say=>other.forEach(say)}));await watch.goto('/');
 assert.deepEqual([watch.errors,watch.cut],[other,0]);
});
test('a frame inside the page does not end the moment, and a failed load does',async()=>{
 const inner=watchPageErrors(fake({before:(say,page)=>{page.emit('framenavigated',{});say(CUT);}}));await inner.goto('/');
 assert.deepEqual([inner.errors,inner.cut],[[],1]);
 const page=fake({fails:true}),watch=watchPageErrors(page);await assert.rejects(watch.goto('/'),/no connection/);page.say(CUT);
 assert.deepEqual([watch.errors,watch.cut],[[CUT],0]);
});
test('the main checks load the page only through the watch and still fail on its errors',()=>{
 const script=readFileSync(new URL('../../scripts/testing/staging_main_checks.mjs',import.meta.url),'utf8');
 assert.deepEqual(script.match(/[\w.()]+\.goto\(/g),['watches.get(p).goto(']);
 assert.match(script,/if\(watch\.errors\.length\)throw Error\(/);assert.doesNotMatch(script,/'pageerror'/);
});
