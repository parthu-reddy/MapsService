import type {Map as MapGL} from 'maplibre-gl';

// Explicit test-build observation only. Default builds expose no hook. Weak
// references retain neither maps nor private geometry; snapshots contain counts,
// never source URLs, coordinates, properties, identifiers or mutation methods.
type Entry={role:'workspace'|'editor';map:WeakRef<MapGL>;removed:boolean};
const maps:Entry[]=[];
export function observeMapResources(map:MapGL,role:Entry['role']){
 if(import.meta.env.VITE_MAPS_RESOURCE_OBSERVER!=='owned-test')return;
 const entry:Entry={role,map:new WeakRef(map),removed:false};maps.push(entry);
 map.once('remove',()=>{entry.removed=true;});
 (window as unknown as {__mapsResourceSnapshot:()=>unknown}).__mapsResourceSnapshot=()=>maps.flatMap(entry=>{
  const map=entry.map.deref();if(!map||entry.removed)return [];
  const style=map.getStyle();
  // These two count-only Evented fields were inspected in the pinned MapLibre
  // 6.15 source. This diagnostic is deliberately version-bound to that build.
  const events=map as unknown as {_listeners?:Record<string,unknown[]>;_oneTimeListeners?:Record<string,unknown[]>};
  const count=(value:Record<string,unknown[]>|undefined)=>Object.values(value??{}).reduce((n,rows)=>n+rows.length,0);
  return [{role:entry.role,sources:Object.keys(style?.sources??{}).length,layers:style?.layers.length??0,listeners:count(events._listeners)+count(events._oneTimeListeners)}];
 });
}
