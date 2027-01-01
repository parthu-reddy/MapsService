// Public presentation state only. This module never constructs service queries.
export const HIGHWAYS = ['motorway','trunk','primary','motorway_link','trunk_link','primary_link','secondary','tertiary','secondary_link','tertiary_link','residential','unclassified','service','living_street','path','track','footway','cycleway','pedestrian'] as const;
const SHOWN = ['homes','food','health','shops','schools','hotels','fuel','money','parks','transit','worship','offices'];
export type Theme = 'streets'|'dark';
export type MapScope = 'india'|'regional';
/** `show`: the groups of places shown alone (search/groups.ts); none shows all. */
export type Filters = {roads:boolean;show:string[];highways:string[]};
export type PublicSelection = {pin?:{code:string;release:string;corners?:boolean};search?:{id:string;release:string;index:string};tile?:{id:string;release:string};/** One of our own providers, whose page anybody may open. */provider?:string};
export const VIEW_LINK_BYTES=2048;
export type View = {lon:number;lat:number;zoom:number;bearing:number;pitch:number;theme:Theme};
export const DEFAULT_VIEW:View = {lon:77.596,lat:12.974,zoom:14,bearing:0,pitch:0,theme:'streets'};
export const DEFAULT_FILTERS:Filters = {roads:true,show:[],highways:[...HIGHWAYS]};
// OSM identifiers travel as decimal strings. Converting them through Number
// would lose identity above 2^53; the owning database uses signed bigint.
export function publicFeatureID(value:unknown):value is string {
  if(typeof value!=='string')return false;
  const match=/^osm:(node|way|relation):([1-9][0-9]{0,18})$/.exec(value);
  return !!match&&(match[2].length<19||match[2]<='9223372036854775807');
}
/** A place a search can give: an OpenStreetMap feature, or an Overture place by its UUID. Tiles name only the first. */
export function publicPlaceID(value:unknown):value is string {
  return publicFeatureID(value)||overturePlace(value);
}
export const overturePlace=(value:unknown):value is string=>typeof value==='string'&&/^overture:[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(value);
export function numberIn(raw:string,min:number,max:number):number {
  if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(raw))throw Error('Enter a finite number.');
  const n=Number(raw);if(!Number.isFinite(n)||n<min||n>max)throw Error(`Enter a number from ${min} to ${max}.`);return n;
}
export function coordinate(lon:string,lat:string):[number,number]{return [numberIn(lon,-180,180),numberIn(lat,-90,90)];}
// Remove sub-micrometre projection noise without moving a rendered boundary to one side.
export function mapPoint(lon:number,lat:number):[number,number]{return coordinate(lon.toFixed(12),lat.toFixed(12));}
export function validateFilters(value:Filters):Filters {
  if(!value||Object.keys(value).sort().join(',')!=='highways,roads,show'||typeof value.roads!=='boolean'||!Array.isArray(value.show)||value.show.length>SHOWN.length||value.show.some(x=>!SHOWN.includes(x))||new Set(value.show).size!==value.show.length||!Array.isArray(value.highways)||value.highways.length>HIGHWAYS.length||value.highways.some(x=>!HIGHWAYS.includes(x as typeof HIGHWAYS[number]))||new Set(value.highways).size!==value.highways.length)throw Error('Unsupported public map filter.');
  return {roads:value.roads,show:SHOWN.filter(x=>value.show.includes(x)),highways:HIGHWAYS.filter(x=>value.highways.includes(x))};
}
export function parseView(search:string):{view:View;filters:Filters;selection?:PublicSelection;mapScope?:MapScope} {
  if(new TextEncoder().encode(search).length>VIEW_LINK_BYTES||/%(?![a-f0-9]{2})/i.test(search))throw Error('The view link exceeds supported limits.');
  const q=new URLSearchParams(search),allowed=['lon','lat','z','bearing','pitch','style','roads','show','highways','pin','postal_release','feature','search_release','index','tile','tile_release','provider','corners','map_scope'];
  for(const k of q.keys())if(!allowed.includes(k)||q.getAll(k).length!==1)throw Error('The view link contains an unsupported or duplicate parameter.');
  const v={...DEFAULT_VIEW};
  for(const [key,param,min,max] of [['lon','lon',-180,180],['lat','lat',-85.051129,85.051129],['zoom','z',0,22],['bearing','bearing',-180,180],['pitch','pitch',0,60]] as const)if(q.has(param))v[key]=numberIn(q.get(param)!,min,max);
  if(q.has('style')){const theme=q.get('style');if(theme!=='streets'&&theme!=='dark')throw Error('Unknown map style.');v.theme=theme;}
  const f={...DEFAULT_FILTERS};
  if(q.has('roads')){if(!['0','1'].includes(q.get('roads')!))throw Error('Invalid visibility filter.');f.roads=q.get('roads')==='1';}
  if(q.has('show'))f.show=q.get('show')!.split(',').filter(Boolean);
  if(q.has('highways'))f.highways=q.get('highways')!.split(',').filter(Boolean);
  const selection:PublicSelection={};
  const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
  const group=(keys:string[])=>{const count=keys.filter(k=>q.has(k)).length;if(count&&count!==keys.length)throw Error('Incomplete public selection.');return !!count;};
  if(q.has('corners')&&(!q.has('pin')||!['0','1'].includes(q.get('corners')!)))throw Error('Invalid postal corner filter.');
  if(group(['pin','postal_release'])){if(!/^[0-9]{6}$/.test(q.get('pin')!)||!uuid.test(q.get('postal_release')!))throw Error('Invalid postal selection.');selection.pin={code:q.get('pin')!,release:q.get('postal_release')!,...(q.get('corners')==='1'?{corners:true}:{})};}
  if(group(['feature','search_release','index'])){if(!publicPlaceID(q.get('feature'))||!uuid.test(q.get('search_release')!)||!/^sha256:[a-f0-9]{64}$/.test(q.get('index')!))throw Error('Invalid search selection.');selection.search={id:q.get('feature')!,release:q.get('search_release')!,index:q.get('index')!};}
  if(group(['tile','tile_release'])){if(!publicFeatureID(q.get('tile'))||! /^[a-f0-9]{64}$/.test(q.get('tile_release')!))throw Error('Invalid tile selection.');selection.tile={id:q.get('tile')!,release:q.get('tile_release')!};}
  if(q.has('provider')){if(!uuid.test(q.get('provider')!))throw Error('Invalid provider selection.');selection.provider=q.get('provider')!;}
  const mapScope=q.get('map_scope');if(mapScope!==null&&mapScope!=='india'&&mapScope!=='regional')throw Error('Unknown map coverage.');
  return {view:v,filters:validateFilters(f),...(Object.keys(selection).length?{selection}:{}),...(mapScope?{mapScope:mapScope as MapScope}:{})};
}
export function viewLink(base:string,view:View,filters:Filters,selection:PublicSelection={},mapScope?:MapScope):string {
  const u=new URL(base);if(!['http:','https:'].includes(u.protocol)||u.username||u.password)throw Error('Unsupported public view origin.');u.search='';u.hash='';const f=validateFilters(filters);
  for(const [key,n] of Object.entries({lon:view.lon,lat:view.lat,z:view.zoom,bearing:view.bearing,pitch:view.pitch}))u.searchParams.set(key,String(n));
  u.searchParams.set('style',view.theme);u.searchParams.set('roads',f.roads?'1':'0');if(f.show.length)u.searchParams.set('show',f.show.join(','));u.searchParams.set('highways',f.highways.join(','));
  if(selection.pin){u.searchParams.set('pin',selection.pin.code);u.searchParams.set('postal_release',selection.pin.release);if(selection.pin.corners)u.searchParams.set('corners','1');}
  if(selection.search){u.searchParams.set('feature',selection.search.id);u.searchParams.set('search_release',selection.search.release);u.searchParams.set('index',selection.search.index);}
  if(selection.tile){u.searchParams.set('tile',selection.tile.id);u.searchParams.set('tile_release',selection.tile.release);}
  if(selection.provider)u.searchParams.set('provider',selection.provider);
  if(mapScope!==undefined)u.searchParams.set('map_scope',mapScope);
  parseView(u.search);return u.href;
}
export function publicReference(properties:Record<string,unknown>):string|null {
  const ref=properties.feature_ref;
  if(!publicFeatureID(ref)||typeof properties.osm_id!=='string')return null;
  return ref===`osm:${properties.osm_type}:${properties.osm_id}`?ref:null;
}
// Old successes AND old failures must be ignored, even if abort is ineffective.
export class RequestEpoch {
  private value=0;
  next(){return ++this.value;}
  current(token:number){return token===this.value;}
}
export const INDIA:[[number,number],[number,number]]=[[67,5],[99,38]];
