import {after,test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import {fileURLToPath} from 'node:url';

// tile-retry against MapLibre's own tile bookkeeping, built from the installed source. It changes a tile's state, which
// MapLibre documents nowhere, so an update of MapLibre must pass here. Only the network, the map around it and the clock
// are stand-ins.
const web=fileURLToPath(new URL('../../apps/web/',import.meta.url)),source=web+'node_modules/maplibre-gl/src/';
const {build}=await import(createRequire(web+'package.json').resolve('rolldown'));
const parts={TileManager:'tile/tile_manager.ts',CanonicalTileID:'tile/tile_id.ts',MercatorTransform:'geo/projection/mercator_transform.ts',LngLat:'geo/lng_lat.ts',Evented:'util/evented.ts'};
const entry=Object.entries(parts).map(([name,file])=>`export {${name}} from ${JSON.stringify(source+file)};`).join('')+`export {tileRetry} from ${JSON.stringify(web+'src/map/tile-retry.ts')};`;
Object.assign(globalThis,{window:globalThis,requestAnimationFrame:run=>setTimeout(()=>run(performance.now()),0),cancelAnimationFrame:clearTimeout,ImageData:class{},matchMedia:()=>({matches:false,addEventListener(){}})});
// A file, not a data: address: an error would print the whole of MapLibre.
const folder=mkdtempSync(tmpdir()+'/tile-retry-'),file=folder+'/maplibre.mjs';after(()=>rmSync(folder,{recursive:true}));
const {output:[{code}]}=await build({input:'entry.ts',write:false,logLevel:'silent',platform:'browser',output:{format:'esm',codeSplitting:false},
 transform:{typescript:{removeClassFieldsWithoutInitializer:true},assumptions:{setPublicClassFields:true}},
 plugins:[{name:'entry',resolveId:id=>id==='entry.ts'?'\0entry.ts':null,load:id=>id==='\0entry.ts'?{code:entry,moduleType:'ts'}:null}]});
const {TileManager,CanonicalTileID,MercatorTransform,LngLat,Evented,tileRetry}=(writeFileSync(file,code),await import(file));
const settle=async()=>{for(let i=0;i<4;i++)await new Promise(done=>setTimeout(done,1));};
const HOME=77.5,AWAY=79;

async function bench(random=()=>.5){
 const requests=[],told=[],view={now:0,lost:0};let timer;
 const actor={sendAsync:({type,data},abort)=>/^(LT|RT)$/.test(type)?new Promise((come,refuse)=>{
  const {x,y,z}=data.tileID.canonical,left=()=>refuse(Object.assign(Error('left'),{name:'AbortError'}));abort?.signal.addEventListener('abort',left);
  requests.push({at:`${z}/${x}/${y}`,come:()=>come(null),fail:(error=Object.assign(Error('503'),{status:503}))=>refuse(error)});
 }):Promise.resolve()};
 const at=new MercatorTransform({minZoom:0,maxZoom:22,minPitch:0,maxPitch:60,renderWorldCopies:true});at.resize(512,512);
 const map=Object.assign(new Evented(),{getPixelRatio:()=>1,_requestManager:{transformRequest:async url=>({url})},_refreshExpiredTiles:true,_fadeDuration:0,cancelPendingTileRequestsWhileZooming:true,_maxTileCacheSize:null,_maxTileCacheZoomLevels:5,transform:at,
  style:{projection:{worldCoordinateHelper:at.worldCoordinateHelper,subdivisionGranularity:{}},_layers:{}}});
 const tiles=new TileManager('basemap',{type:'vector',tiles:['https://tiles.test/{z}/{x}/{y}'],minzoom:0,maxzoom:14},{getReadyActor:()=>actor,waitForInitComplete:async()=>{}});
 tiles.used=true;tiles.setEventedParent(map,()=>({sourceId:'basemap'}));
 // As ui/map.ts and ui/events.ts pass them on.
 for(const name of ['data','dataabort'])map.on(name,({tile,sourceId})=>map.fire({type:'source'+name,tile,sourceId}));
 Object.assign(map,{getSource:()=>tiles.getSource(),isSourceLoaded:()=>tiles.loaded(),refreshTiles:(_,ids)=>tiles.refreshTiles(ids.map(({x,y,z})=>new CanonicalTileID(z,x,y)))});
 tiles.onAdd(map);await settle();assert.ok(tiles._sourceLoaded);tiles.updateCacheSize=()=>tiles._outOfViewCache.setMaxSize(50);
 const retry=tileRetry(map,{changed:now=>told.push(now),nothing:()=>{view.lost++;},online:new EventTarget(),random,
  time:{now:()=>view.now,after:(ms,run)=>{const mine=timer={at:view.now+ms,run};return()=>{if(timer===mine)timer=undefined;};}}});
 map.on('error',event=>retry.failed(event));
 return {requests,told,view,retry,
  copies:at=>tiles._inViewTiles.getAllTiles().filter(({tileID:{canonical:{x,y,z}}})=>`${z}/${x}/${y}`===at).map(tile=>tile.state),
  states:()=>Object.fromEntries(tiles._inViewTiles.getAllTiles().map(({tileID:{canonical:{x,y,z}},state})=>[`${z}/${x}/${y}`,state])),
  async move(lon,zoom=14){at.setZoom(zoom);at.setCenter(new LngLat(lon,12.9));tiles.update(at);await settle();},
  async answer(how){for(const request of requests.splice(0))how(request);await settle();},
  async pass(ms){const end=view.now+ms;while(timer&&timer.at<=end){const {at,run}=timer;timer=undefined;view.now=Math.max(view.now,at);run();await settle();}view.now=end;}};
}
const come=request=>request.come(),fail=request=>request.fail();
/** A view in which every tile came except one, which failed once. */
async function oneLost(){
 const b=await bench();await b.move(HOME);const [lost]=b.requests.splice(0,1);await b.answer(come);lost.fail();await settle();await b.answer(come);
 assert.equal(b.states()[lost.at],'errored');return {...b,lost:lost.at};
}

test('MapLibre asks for the lost tile again and shows it',async()=>{
 const b=await oneLost();await b.pass(1000);assert.deepEqual(b.requests.map(r=>r.at),[b.lost]);
 await b.answer(come);assert.equal(b.states()[b.lost],'loaded');assert.deepEqual(b.told,[]);
});
test('a tile that leaves the view while it is asked for again is asked for anew on the way back',async()=>{
 const b=await oneLost();await b.pass(1000);await b.move(AWAY);
 await b.answer(r=>r.at===b.lost?r.fail():r.come());await b.pass(60000);assert.deepEqual(b.told,[]);
 await b.move(HOME);assert.ok(b.requests.some(r=>r.at===b.lost),'the hole stays');await b.answer(come);assert.equal(b.states()[b.lost],'loaded');
});
test('beyond the last zoom every copy of a lost tile comes back, also one that was not due yet',async()=>{
 let turn=0;const b=await bench(()=>turn++%2);await b.move(HOME,16);const lost=b.requests[0].at;assert.match(lost,/^14\//);
 // MapLibre asks for coarser copies of a tile that failed, so the copies fail one after the other.
 for(let i=0;i<3;i++){await b.answer(r=>r.at===lost?r.fail():r.come());await b.move(HOME,16);}
 assert.ok(b.copies(lost).length>1);
 for(let i=0;i<20&&!b.copies(lost).includes('loading');i++)await b.pass(100);
 assert.ok(!b.copies(lost).includes('expired'),'a copy counts as a tile with data');
 await b.move(AWAY,16);await b.answer(r=>r.at===lost?r.fail():r.come());await b.pass(60000);await b.answer(come);
 await b.move(HOME,16);await b.answer(come);await b.pass(60000);await b.answer(come);
 assert.deepEqual([...new Set(b.copies(lost))],['loaded']);assert.deepEqual(b.told,[]);
});
test('no message for a tile whose last retry failed out of view',async()=>{
 const b=await oneLost();for(const wait of [1000,2000,4000]){await b.pass(wait);await b.answer(fail);}
 await b.pass(8000);await b.move(AWAY);await b.answer(r=>r.at===b.lost?r.fail():r.come());await b.pass(60000);assert.deepEqual(b.told,[]);
});
test('the coarser tile stays in place of a hole while it is asked for again',async()=>{
 const b=await bench();await b.move(HOME,13);await b.answer(come);await b.move(HOME,14);await b.answer(fail);await b.move(HOME,14);
 const coarse=()=>Object.keys(b.states()).filter(at=>at.startsWith('13/')).length,before=coarse();assert.ok(before);
 await b.pass(1000);await b.move(HOME+.0001,14);assert.equal(coarse(),before);
});
test('a first load that never gets a tile ends as a lost map, also when the visitor moves meanwhile',async()=>{
 const b=await bench();await b.move(HOME);await b.answer(fail);await b.pass(1000);await b.move(AWAY);
 for(let i=0;i<20&&!b.view.lost;i++){await b.answer(fail);await b.pass(5000);}
 assert.equal(b.view.lost,1);assert.equal(b.retry.waiting(),false);
});
