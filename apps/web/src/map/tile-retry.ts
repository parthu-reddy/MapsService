import type {Map as MapGL} from 'maplibre-gl';

// MapLibre asks for a tile once: a tile that failed stays a hole until it leaves the view. This asks again.
type Tile={aborted?:boolean;state?:string;actor?:unknown;tileID:{canonical:{x:number;y:number;z:number}}};
/** `due` is when to ask again; without it the tile is being asked for, or was given up. */
type Missing={tile:Tile;source:string;tries:number;due?:number;givenUp:boolean};
type Clock={now():number;after(ms:number,run:()=>void):()=>void};
type TileEvent={tile?:Tile;sourceId?:string;error?:unknown};

const TRIES=4,TRIES_BEFORE_ANY=2,FIRST_WAIT_MS=1000,AT_ONCE=6,BETWEEN_MS=500;
const clock:Clock={now:()=>performance.now(),after:(ms,run)=>{const id=setTimeout(run,ms);return()=>clearTimeout(id);}};
/** Only a refusal is final. No status at all is an answer that broke off on its way, or that could not be decoded. */
const passing=(error:unknown)=>{const status=(error as {status?:unknown}|undefined)?.status;return typeof status!=='number'||status===0||status===408||status===429||status>=500;};

/** Watches one map. `changed` hears whether some tiles in view were given up while others came, `nothing` that not one tile ever came. */
export function tileRetry(map:Pick<MapGL,'on'|'getSource'|'refreshTiles'|'isSourceLoaded'>,{changed,nothing,online=window,time=clock,random=Math.random}:{
 changed:(givenUp:boolean)=>void;nothing:()=>void;online?:Pick<EventTarget,'addEventListener'|'removeEventListener'>;time?:Clock;random?:()=>number}){
 const missing=new Map<Tile,Missing>();let any=false,told=false,cancel:(()=>void)|undefined,lastAsked=-Infinity;
 const tell=()=>{const now=any&&[...missing.values()].some(m=>m.givenUp);if(now!==told){told=now;changed(now);}};
 /** Others may still be on their way, on a slow line: whichever ends last decides. */
 function lostAll(){
  if(any||!missing.size||![...missing.values()].every(m=>m.givenUp&&map.getSource(m.source)&&map.isSourceLoaded(m.source)))return;
  missing.clear();nothing();
 }
 function plan(){
  cancel?.();cancel=undefined;
  const due=[...missing.values()].flatMap(m=>m.due??[]);
  if(due.length)cancel=time.after(Math.max(0,Math.min(...due)-time.now(),lastAsked+BETWEEN_MS-time.now()),ask);
 }
 function ask(){
  cancel=undefined;
  const batches=new Map<string,Map<string,Tile['tileID']['canonical']>>(),asked:Tile[]=[];let count=0;
  for(const m of [...missing.values()].filter(m=>m.due!==undefined&&m.due<=time.now()).sort((a,b)=>a.due!-b.due!)){
   const at=m.tile.tileID.canonical,key=at.z+'/'+at.x+'/'+at.y,batch=batches.get(m.source)??new Map<string,typeof at>();
   if(!batch.has(key)&&count===AT_ONCE)continue;
   if(!batch.has(key)){batch.set(key,at);batches.set(m.source,batch);count++;}
  }
  // One call reloads every failed copy of an address, and beyond the last zoom each has some: also those due later or given up.
  for(const m of missing.values()){const at=m.tile.tileID.canonical;if(batches.get(m.source)?.has(at.z+'/'+at.x+'/'+at.y)){m.due=undefined;asked.push(m.tile);}}
  if(count)lastAsked=time.now();
  for(const [source,batch] of batches)if(map.getSource(source))map.refreshTiles(source,[...batch.values()]);
  // MapLibre 6.15 now takes the empty tile for one that has data and is only out of date: it would drop the coarser tile
  // shown in its place, and keep the failed one for later when it leaves the view. It is a tile being loaded.
  for(const tile of asked)if(tile.state==='expired'){tile.state='loading';delete tile.actor;}
  plan();
 }
 function forget(tile?:Tile){if(tile&&missing.delete(tile)){tell();plan();}lostAll();}
 function again(){
  for(const m of missing.values())if(m.givenUp||m.due!==undefined){m.givenUp=false;m.tries=0;m.due=time.now();}
  tell();plan();
 }
 map.on('sourcedata',event=>{const {tile,sourceId}=event as TileEvent;if(!tile)return;if(sourceId&&map.getSource(sourceId)?.type==='vector'&&!any){any=true;tell();}forget(tile);});
 map.on('sourcedataabort',event=>forget((event as TileEvent).tile));
 map.on('idle',lostAll);
 online.addEventListener('online',again);
 return {
  /** Takes a map error that is one lost tile of the base map; any other is the caller's. */
  failed(event:object):boolean{
   const {tile,sourceId,error}=event as TileEvent;
   if(!tile||!sourceId||map.getSource(sourceId)?.type!=='vector')return false;
   if(tile.aborted)return true;
   const m=missing.get(tile)??{tile,source:sourceId,tries:0,givenUp:false};missing.set(tile,m);
   m.givenUp=!passing(error)||m.tries>=(any?TRIES:TRIES_BEFORE_ANY);
   m.due=m.givenUp?undefined:time.now()+FIRST_WAIT_MS*2**m.tries++*(.5+random());
   tell();plan();lostAll();return true;
  },
  /** True while tiles fail and none has come: the map is then neither ready nor lost. */
  waiting:()=>!any&&missing.size>0,
  again,
  /** Another style has tiles of its own. */
  clear(){missing.clear();tell();plan();},
  stop(){cancel?.();cancel=undefined;missing.clear();online.removeEventListener('online',again);}
 };
}
