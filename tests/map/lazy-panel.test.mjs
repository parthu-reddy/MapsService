import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createRequire,registerHooks} from 'node:module';
registerHooks({resolve(s,c,next){return next(s.startsWith('.')&&!/\.[a-z]+$/.test(s)&&c.parentURL?.includes('/apps/web/src/')?s+'.ts':s,c);}});
const require=createRequire(new URL('../../apps/web/package.json',import.meta.url));
const {createElement}=require('react'),{renderToReadableStream}=require('react-dom/server');
const {LoadBoundary,lazyLoad}=await import('../../apps/web/src/lazy-panel.ts');
const {maplibrePreload}=await import('../../scripts/dev/maplibre-assets.mjs');
const {version}=require('./node_modules/maplibre-gl/package.json');

test('only a chunk that did not load is answered with the retry; another error travels on',()=>{
  const boundary=new LoadBoundary({failed:retry=>['failed',retry],retry:'again',children:'panel'});
  assert.equal(boundary.render(),'panel');
  const other=Error('render bug');
  boundary.state=LoadBoundary.getDerivedStateFromError(other);
  assert.throws(()=>boundary.render(),error=>error===other);
});

/** Renders once on the server, where a rejected lazy import reaches onError with what the boundary would be given. */
async function render(Panel){
  const errors=[],original=console.info,logs=[];console.info=line=>logs.push(JSON.parse(line));
  try{
    const stream=await renderToReadableStream(createElement(Panel,{name:'owned'}),{onError:error=>{errors.push(error);}});
    await stream.allReady;return {html:await new Response(stream).text(),errors,logs};
  }finally{console.info=original;}
}

test('a panel loads its own component, and a failed load is what the retry answers, without its URL in the log',async()=>{
  const loaded=await render(lazyLoad(async()=>({name})=>createElement('b',null,name),()=>null));
  assert.match(loaded.html,/<b>owned<\/b>/);assert.deepEqual(loaded.errors,[]);
  const failed=await render(lazyLoad(async()=>{throw Error('https://maps.example/assets/secret.js');},()=>null,({name})=>createElement('i',null,'waiting '+name)));
  assert.match(failed.html,/<i>waiting owned<\/i>/);assert.equal(failed.errors.length,1);
  const boundary=new LoadBoundary({failed:retry=>['failed',retry],retry:'again',children:'panel'});
  boundary.state=LoadBoundary.getDerivedStateFromError(failed.errors[0]);
  assert.deepEqual(boundary.render(),['failed','again']);
  assert.equal(failed.logs.length,1);
  const {run_id,elapsed_ms,...line}=failed.logs[0];
  assert.deepEqual(line,{operation:'web_chunk',stage:'load',error_kind:'unavailable'});
  assert.ok(run_id&&elapsed_ms>=0);assert.ok(!JSON.stringify(failed.logs).includes('secret'));
});

test('a chunk that has already arrived is drawn at once, without the fallback React would hold for 300 ms',async()=>{
  let asked=0;const Name=({name})=>createElement('b',null,name);
  const panel=loaded=>lazyLoad(async()=>{asked++;return Name;},()=>null,()=>createElement('i',null,'waiting'),loaded);
  const present=await render(panel(()=>Name));
  // React marks a Suspense boundary with <!--$-->: none may be left between the page and the map.
  assert.equal(present.html,'<b>owned</b>');assert.equal(asked,0);
  assert.match((await render(panel(()=>null))).html,/<!--\$-->/);assert.equal(asked,1);
});

const chunk=(fileName,imports=[],extra={})=>({type:'chunk',fileName,imports,dynamicImports:[],isEntry:false,facadeModuleId:null,...extra});
const bundle=chunks=>Object.fromEntries(chunks.map(c=>[c.fileName,c]));
const built=()=>bundle([
  chunk('assets/index-a.js',['assets/react-b.js'],{isEntry:true,dynamicImports:['assets/Workspace-c.js','assets/AreaStudio-e.js']}),
  chunk('assets/react-b.js'),
  chunk('assets/Workspace-c.js',['assets/react-b.js','assets/maplibre-d.js'],{facadeModuleId:'/repo/apps/web/src/map/Workspace.tsx'}),
  chunk('assets/maplibre-d.js',['assets/react-b.js']),
  chunk('assets/AreaStudio-e.js',['assets/maplibre-d.js','assets/terra-f.js']),
  chunk('assets/terra-f.js'),
  {type:'asset',fileName:'assets/index.css'},
]);
const tags=(base,files)=>{const plugin=maplibrePreload();plugin.configResolved({base});return plugin.transformIndexHtml.handler('<html></html>',{bundle:files});};

test('the page preloads the workspace chunks the entry does not already bring, and the MapLibre worker',()=>{
  for(const base of ['/','/maps/']){
    const found=tags(base,built());
    assert.deepEqual(found.map(t=>t.attrs.href),
      ['assets/Workspace-c.js','assets/maplibre-d.js','assets/maplibre-gl-worker.mjs?v='+version].map(f=>base+f));
    for(const tag of found){assert.equal(tag.tag,'link');assert.equal(tag.attrs.rel,'modulepreload');assert.equal(tag.injectTo,'head');}
  }
});

test('the worker URL is the one MapLibre builds beside its own module',async()=>{
  const {readFileSync}=await import('node:fs');
  const source=readFileSync(new URL('../../apps/web/node_modules/maplibre-gl/dist/maplibre-gl.mjs',import.meta.url),'utf8');
  assert.ok(source.includes('`maplibre-gl-worker.mjs`,n=new URL(`./${t}`,e);return n.searchParams.set(`v`,l),n.href'));
  assert.ok(source.includes('l=`'+version+'`'));
});

test('a build without the workspace chunk fails instead of shipping a page that preloads nothing',()=>{
  const files=built();delete files['assets/Workspace-c.js'];
  assert.throws(()=>tags('/',files),{message:'MAPS_STARTUP_PRELOAD_CHUNK_MISSING'});
});
