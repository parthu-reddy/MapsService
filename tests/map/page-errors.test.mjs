import assert from 'node:assert/strict';
import {EventEmitter} from 'node:events';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {pageHeaders,watchPageErrors} from '../../scripts/testing/page_errors.mjs';
const CUT='/maps.labouffe.in/api/v1/maps-session/session due to access control checks.';
// A page whose load runs `before` while the old page is still there and `after` once the new one has taken over.
function fake({at='https://maps.labouffe.in/',before=()=>{},after=()=>{},fails=false}={}){
 const page=new EventEmitter(),main={},say=message=>page.emit('pageerror',Error(message));
 page.url=()=>at;page.mainFrame=()=>main;page.say=say;page.addInitScript=async()=>{};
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
test('a refusal by the security policy of the page is an error, other console lines are not',()=>{
 const page=fake(),watch=watchPageErrors(page),refused="Refused to load the image because it violates the following Content Security Policy directive: img-src 'self'";
 for(const text of [refused,'WebGL warning','Content-Security-Policy: blocked'])page.emit('console',{text:()=>text});
 assert.deepEqual(watch.errors,[refused,'Content-Security-Policy: blocked']);
});
test('only the statistics script that Cloudflare adds is counted apart, in the words of each browser',()=>{
 const beacon='https://static.cloudflareinsights.com/beacon.min.js/vce701823e78c43',page=fake(),watch=watchPageErrors(page),say=text=>page.emit('console',{text:()=>text});
 const words=[at=>`Loading the script '${at}' violates the following Content Security Policy directive: "script-src 'self'".`,
  at=>`Refused to load ${at} because it does not appear in the script-src directive of the Content Security Policy.`,
  at=>`[JavaScript Error: "Content-Security-Policy: The page’s settings blocked a script (script-src-elem) at ${at} from being executed"]`];
 for(const word of words)say(word(beacon));
 assert.deepEqual([watch.errors,watch.edge],[[],3]);
 const others=['https://static.cloudflareinsights.com/other.js','https://evil.example/beacon.min.js/v1','https://evil.example/?https://static.cloudflareinsights.com/beacon.min.js/v1'];
 for(const at of others)for(const word of words)say(word(at));
 assert.deepEqual([watch.errors.length,watch.edge],[9,3]);
});
test('a refused style in WebKit is told apart by the event of the page',async()=>{
 const page=fake(),watch=watchPageErrors(page),line=text=>page.emit('console',{text:()=>text});
 const refused=(directive,on='',from='')=>{line('Refused to apply a stylesheet because of the Content Security Policy.');line('page-policy '+JSON.stringify({directive,blocked:'inline',on,from}));};
 refused('style-src-attr','SELECT');refused('style-src-attr');page.screenshot=async()=>refused('style-src-elem');await watch.picture({});
 assert.deepEqual([watch.errors,watch.own],[[],3]);
 refused('style-src-elem');refused('style-src-attr','DIV');refused('style-src-elem','SELECT');page.screenshot=async()=>refused('style-src-elem','','/x.js');await watch.picture({});
 assert.deepEqual([watch.errors.length,watch.own],[4,3]);
});
test('a refused style without an event is an error, and other browsers are read once',()=>{
 const page=fake(),watch=watchPageErrors(page),line=text=>page.emit('console',{text:()=>text});
 line('Refused to apply a stylesheet because of the Content Security Policy.');assert.deepEqual(watch.errors,['1 refused styles without a reason']);
 const other=fake(),seen=watchPageErrors(other);other.emit('console',{text:()=>'Refused to apply inline style, Content Security Policy'});
 other.emit('console',{text:()=>'page-policy {"directive":"style-src-attr","on":"DIV"}'});assert.equal(seen.errors.length,1);
});
test('the main checks load the page only through the watch and still fail on its errors',()=>{
 const script=readFileSync(new URL('../../scripts/testing/staging_main_checks.mjs',import.meta.url),'utf8');
 assert.deepEqual(script.match(/[\w.()]+\.goto\(/g),['watches.get(p).goto(']);
 assert.match(script,/if\(watch\.errors\.length\)throw Error\(/);assert.doesNotMatch(script,/'pageerror'|\.screenshot\(/);
});
test('the page headers are read from the proxy file that is deployed',()=>{
 const headers=pageHeaders(readFileSync(new URL('../../deploy/Caddyfile.cloudflare',import.meta.url),'utf8'));
 assert.deepEqual(Object.keys(headers).sort(),['content-security-policy','permissions-policy','referrer-policy']);
 assert.equal(headers['referrer-policy'],'strict-origin-when-cross-origin');
 assert.throws(()=>pageHeaders(' header Referrer-Policy x\n'),/not in the Caddyfile/);
});
