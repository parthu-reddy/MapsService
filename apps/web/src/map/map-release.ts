import {checkRelease,readRelease,type AssetRelease} from '../map-assets/load';
import {countryMap,type CountryMap} from './country';
import {publicJSON,type ReleaseClient} from './release';
import {terrainPrefix} from './terrain';

type Bounds=[[number,number],[number,number]];
export type MapSource={releaseURL:string;release?:ReleaseClient;countryURL?:string;terrainURL?:string;isCountry:boolean;assets?:AssetRelease|null};
export type MapRelease={
 assets:AssetRelease;assetPrefix:string;tilePrefix:string;elevationPrefix?:string;
 /** The tile release's hash, which a selection carries. */
 revision:string;
 regionalBounds?:Bounds;
 /** Rewrites a resource to the pinned release set; absent when the map comes from the public map services. */
 inSet?:(raw:string,signal:AbortSignal)=>Promise<Response>;
 resource:(raw:string)=>string};

/** Finds and checks everything the map is built from, before MapLibre is given any of it. */
export async function mapRelease({releaseURL,release,countryURL,terrainURL,isCountry,assets:startupAssets}:MapSource,signal:AbortSignal,onCountry:(country:CountryMap)=>void):Promise<MapRelease>{
 let mapURL=releaseURL,expectedTileJSON:string|undefined,regionalBounds:Bounds|undefined,country:CountryMap|undefined;
 const set=release&&!releaseURL&&!isCountry?release:undefined;
 if(isCountry){if(!countryURL)throw Error('India basemap is not configured for this workspace.');country=await countryMap(countryURL,signal);mapURL=country.assetRelease;onCountry(country);}
 if(set){
  const entry=await publicJSON(await set.request('tiles','map.json',signal),4096);
  if(entry.version!==1||typeof entry.assets!=='string'||typeof entry.tilejson!=='string')throw Error('Invalid public map resources.');
  mapURL=set.resource(entry.assets);expectedTileJSON=set.resource(entry.tilejson);
  if(entry.bounds!==undefined){const b=entry.bounds;if(!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||b[0]>=b[2]||b[1]>=b[3]||b[0]<-180||b[2]>180||b[1]<-85||b[3]>85)throw Error('Invalid regional map bounds.');regionalBounds=[[b[0],b[1]],[b[2],b[3]]];}
 }
 const configured=new URL(mapURL,location.href);
 if(configured.username||configured.password||configured.search||configured.hash||!(configured.protocol==='https:'||configured.protocol==='http:'&&['localhost','127.0.0.1'].includes(configured.hostname)))throw Error('Configure a trusted public map release URL.');
 const inSet=set?async(raw:string,at:AbortSignal)=>set.request('tiles',set.resource(raw).slice(set.pin!.services.tiles.length),at):undefined;
 // The startup document already carries the release this build names; read release.json only when it does not.
 const known=!inSet&&startupAssets&&startupAssets.asset_url+'/release.json'===configured.href?checkRelease(startupAssets,configured.href):undefined;
 const assets=known??await readRelease(configured.href,signal,inSet);
 const tiles=new URL(assets.tilejson),base=new URL(assets.asset_url);
 if(tiles.origin!==base.origin||tiles.search||tiles.hash||tiles.username||!/^\/.*public\/[a-f0-9]{64}\/basemap.json$/.test(tiles.pathname))throw Error('Invalid public tile release.');
 if(set){set.resource(tiles.href);set.resource(base.href);if(tiles.href!==expectedTileJSON)throw Error('Invalid public map resources.');}
 let elevationPrefix:string|undefined;try{if(terrainURL&&!isCountry)elevationPrefix=terrainPrefix(terrainURL,location.origin);}catch{/* Invalid optional elevation cannot take down public browsing. */}
 if(country&&tiles.pathname!=='/public/'+country.archive+'/basemap.json')throw Error('India map archive identity changed.');
 return {assets,assetPrefix:base.href+'/',tilePrefix:tiles.href.slice(0,tiles.href.lastIndexOf('/')+1),elevationPrefix,revision:tiles.pathname.split('/').at(-2)!,regionalBounds,inSet,resource:raw=>set?set.resource(raw):raw};
}
/** Asks for the tile description beside the style. MapLibre learns its address only from the style, so the first tiles
 * waited for one more round trip. Now the answer is in the browser's cache by then, where it may stay for good; Safari
 * asks a second time while the first is still on its way (0.9 KB). A failure is left to MapLibre,
 * which asks again and reports it. A pinned release set is not kept in the cache, so it is not asked. */
export function askForTiles({assets,inSet}:Pick<MapRelease,'assets'|'inSet'>,signal:AbortSignal):void{
 if(inSet)return;
 void fetch(assets.tilejson,{signal,credentials:'omit',redirect:'error'}).then(response=>response.arrayBuffer()).catch(()=>{/* MapLibre reports it. */});
}
/** The one place that decides which address the map may ask for: a file of the checked release, and nothing else. */
export function approvedResource(raw:string,from:Pick<MapRelease,'assetPrefix'|'tilePrefix'|'elevationPrefix'|'resource'>):string{
 const {elevationPrefix}=from,elevation=elevationPrefix&&new URL(raw,location.href).href.startsWith(elevationPrefix);
 const url=new URL(elevation?raw:from.resource(raw),location.href);
 if(url.username||url.password||url.search||url.hash||![from.tilePrefix,from.assetPrefix,...(elevationPrefix?[elevationPrefix]:[])].some(prefix=>url.href.startsWith(prefix)))throw Error('Unapproved public map resource.');
 return url.href;
}
