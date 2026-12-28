import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(/^\.\.?\/[\w/-]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const {VerifiedAssets,checkRelease,loadVerified,readRelease,REQUIRED_ASSETS}=await import('../../apps/web/src/map-assets/load.ts');

const revision='a'.repeat(64),base='https://maps.invalid/assets/'+revision,index=base+'/release.json';
const stack='Noto%20Sans%20Regular,Noto%20Sans%20Devanagari%20Regular';
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
// Every file has its own bytes, so one file served in another's place is a mismatch too.
const bytes=name=>Buffer.from(name.endsWith('.json')?JSON.stringify({file:name}):'bytes of '+name);
const release=()=>({version:1,revision,asset_url:base,tilejson:'https://maps.invalid/public/'+'b'.repeat(64)+'/basemap.json',files:Object.fromEntries(REQUIRED_ASSETS.map(name=>[name,{sha256:sha(bytes(name)),content_type:'application/octet-stream'}]))});
const good=name=>new Response(bytes(name),{headers:{'content-type':'application/octet-stream'}});
const ask=(assets,path,type='arrayBuffer',controller=new AbortController())=>loadVerified({url:assets.url(base+'/'+path),type},controller);

/** Run with a fetch that answers from `serve(name, calls so far)`, and collect the requests, log lines and reports. */
async function served(serve,run){
 const {fetch}=globalThis,{info}=console,calls=[],logs=[],failed=[];
 globalThis.fetch=async(url,init)=>{const name=String(url).slice(base.length+1);calls.push({name,...init});return serve(name,calls.length,init);};
 console.info=value=>logs.push(JSON.parse(value));
 const assets=new VerifiedAssets(release(),error=>failed.push(error.message));
 try{return await run(assets,{calls,logs,failed});}finally{assets.close();globalThis.fetch=fetch;console.info=info;}
}

test('every kind of file reaches the map as checked bytes, downloaded once from its own address',()=>served(good,async(assets,{calls,logs,failed})=>{
 assert.deepEqual((await ask(assets,'styles/streets.json','json')).data,{file:'styles/streets.json'});
 assert.deepEqual((await ask(assets,'sprites/poi@2x.json','json')).data,{file:'sprites/poi@2x.json'});
 for(const [path,name] of [['sprites/poi@2x.png'],['fonts/NotoSansDevanagari-Regular.ttf'],['glyphs/'+stack+'/2304-2559.pbf','glyphs/2304-2559.pbf']])
  assert.deepEqual(Buffer.from((await ask(assets,path,path.endsWith('.png')?'image':'arrayBuffer')).data),bytes(name??path));
 assert.deepEqual(calls.map(c=>c.name),['styles/streets.json','sprites/poi@2x.json','sprites/poi@2x.png','fonts/NotoSansDevanagari-Regular.ttf','glyphs/2304-2559.pbf']);
 // The browser's cache may answer, no account cookie is sent and no redirect is followed.
 for(const c of calls){assert.equal(c.cache,'default');assert.equal(c.credentials,'omit');assert.equal(c.redirect,'error');}
 // One line for the style; the other files are counted into the asset stage's line when the map loads.
 assert.deepEqual(logs.map(l=>[l.operation,l.stage,l.error_kind]),[['startup','style_verify',null]]);assert.deepEqual(failed,[]);
 assets.mapLoad(null);assets.mapLoad('resources_unavailable');
 assert.deepEqual(logs.slice(1).map(l=>[l.stage,l.error_kind,l.files]),[['asset_verify',null,4],['map_load',null,undefined]]);
 for(const l of logs){assert.equal(l.run_id,logs[0].run_id);assert.ok(Number.isFinite(l.elapsed_ms)&&l.elapsed_ms>=0);}
}));

test('a map that cannot load says so once, and reports no asset stage as done',()=>served(good,async(assets,{logs})=>{
 assets.mapLoad('graphics_unavailable');assets.mapLoad(null);
 assert.deepEqual(logs.map(l=>[l.stage,l.error_kind]),[['map_load','graphics_unavailable']]);
}));

for(const [kind,path,name=path] of [['style','styles/dark.json'],['sprite','sprites/poi.png'],['glyph','glyphs/'+stack+'/0-255.pbf','glyphs/0-255.pbf'],['font','fonts/NotoSansKannada-Regular.ttf']])
 test('a changed '+kind+' byte is fetched past the cache once, then refused and reported',()=>served(()=>{const b=bytes(name);b[0]^=1;return new Response(b,{headers:{'content-type':'application/octet-stream'}});},async(assets,{calls,logs,failed})=>{
  await assert.rejects(ask(assets,path),/integrity failed/);
  assert.deepEqual(calls.map(c=>[c.name,c.cache]),[[name,'default'],[name,'reload']]);
  assert.equal(failed.length,1);assert.match(failed[0],/integrity failed/);
  const stage=name.startsWith('styles/')?'style_verify':'asset_verify';
  assert.deepEqual(logs.map(l=>[l.operation,l.stage,l.step,l.error_kind]),[['startup',stage,'integrity','mismatch_retried'],['startup',stage,'integrity','mismatch_refused']]);
  for(const l of logs){assert.deepEqual(Object.keys(l).sort(),['elapsed_ms','error_kind','operation','run_id','stage','step']);assert.match(l.run_id,/^[a-f0-9-]{36}$/);}
  assert.doesNotMatch(JSON.stringify(logs),/maps\.invalid|glyphs|fonts|styles\/|sprites/);
 }));

test('a damaged cached copy is replaced by one forced download',()=>served((name,n)=>n===1?new Response('stale',{headers:{'content-type':'application/octet-stream'}}):good(name),async(assets,{calls,failed})=>{
 assert.deepEqual(Buffer.from((await ask(assets,'sprites/poi.png')).data),bytes('sprites/poi.png'));
 assert.deepEqual(calls.map(c=>c.cache),['default','reload']);assert.deepEqual(failed,[]);
}));

test('a wrong type, a missing file and an oversized body are refused',async()=>{
 await served(name=>new Response(bytes(name),{headers:{'content-type':'text/plain'}}),async assets=>assert.rejects(ask(assets,'sprites/poi.png'),/integrity failed/));
 await served(()=>new Response('missing',{status:404}),async(assets,{calls,logs,failed})=>{
  await assert.rejects(ask(assets,'sprites/poi.png'),/unavailable: sprites\/poi\.png/);
  assert.equal(calls.length,1);assert.equal(failed.length,1);assert.deepEqual(logs.map(l=>[l.stage,l.step,l.error_kind]),[['asset_verify','resource_transport','resource_rejected']]);
 });
 let cancelled=false;
 await served(()=>new Response(new ReadableStream({start(c){c.enqueue(new Uint8Array(1048577));},cancel(){cancelled=true;}}),{headers:{'content-type':'application/octet-stream'}}),async assets=>assert.rejects(ask(assets,'sprites/poi.png'),/bounded release limit/));
 assert.equal(cancelled,true);
});

test('a file outside the release is never requested',()=>served(good,async(assets,{calls,failed})=>{
 for(const path of ['glyphs/'+stack+'/65536-65791.pbf','glyphs/a/b/0-255.pbf','../forbidden','constructor'])await assert.rejects(ask(assets,path),/not in this release/);
 assert.throws(()=>assets.url('https://other.invalid/sprites/poi.png'),/Unapproved/);
 assert.throws(()=>assets.url('https://maps.invalid/assets/'+'c'.repeat(64)+'/sprites/poi.png'),/Unapproved/);
 assert.equal(calls.length,0);assert.equal(failed.length,4);
}));

test('a cancelled request is not a failure, and a closed release answers nothing',()=>served((name,n,init)=>new Promise((_,reject)=>init.signal.addEventListener('abort',()=>reject(init.signal.reason),{once:true})),async(assets,{logs,failed})=>{
 const controller=new AbortController(),request=ask(assets,'sprites/poi.png','image',controller);
 controller.abort();
 await assert.rejects(request,/abort/i);assert.deepEqual(logs,[]);assert.deepEqual(failed,[]);
 const url=assets.url(base+'/sprites/poi.png');assets.close();
 await assert.rejects(loadVerified({url,type:'image'},new AbortController()),/Unapproved/);
}));

test('each map is answered by its own release',()=>served(good,async assets=>{
 const seen=[],other=new VerifiedAssets(release(),()=>{},async url=>{seen.push(url);return good(url.slice(base.length+1));});
 try{await ask(other,'sprites/poi.png');await ask(assets,'sprites/poi.json','json');assert.deepEqual(seen,[base+'/sprites/poi.png']);}finally{other.close();}
}));

test('a release is accepted only at its own address with exactly the required files',async()=>{
 assert.equal(checkRelease(release(),index).revision,revision);
 const entry={sha256:'d'.repeat(64),content_type:'x'},last=REQUIRED_ASSETS.at(-1);
 for(const [fault,change] of Object.entries({
  traversal:r=>{delete r.files[last];r.files['../forbidden']=entry;},missing:r=>{delete r.files[last];},extra:r=>{r.files['glyphs/65536-65791.pbf']=entry;},
  hash:r=>{r.files[last].sha256='x';},revision:r=>{r.revision='c'.repeat(64);},origin:r=>{r.asset_url='https://other.invalid/assets/'+revision;},version:r=>{r.version=2;},files:r=>{r.files=null;},
 })){const r=release();change(r);assert.throws(()=>checkRelease(r,index),/Invalid map asset release/,fault);}
 for(const value of [null,'x',[]])assert.throws(()=>checkRelease(value,index),/Invalid map asset release/);
 const signal=new AbortController().signal;
 assert.equal((await readRelease(index,signal,async()=>Response.json(release()))).revision,revision);
 await assert.rejects(readRelease(index,signal,async()=>new Response('',{status:503})),/index unavailable/);
});
