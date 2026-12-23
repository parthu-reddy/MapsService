import type {Theme,View} from './model';

type Camera={getCenter():{lat:number;wrap():{lng:number}};getZoom():number;getBearing():number;getPitch():number};
/** The map's camera as the public view: a centre past the antimeridian is brought back into range. */
export function viewOf(map:Camera,theme:Theme):View{
 const centre=map.getCenter();
 return {lon:centre.wrap().lng,lat:centre.lat,zoom:map.getZoom(),bearing:map.getBearing(),pitch:map.getPitch(),theme};
}
/** The camera may be remembered or shared only while it says nothing private: not while it shows a private selection, and
 * not from the moment a location is asked for. */
export function cameraIsPublic(state:{privateFocus:boolean;sensitiveLocation:boolean;locating:boolean}):boolean{
 return !state.privateFocus&&!state.sensitiveLocation&&!state.locating;
}
export function coordinateMessage(lat:number):string{
 return Math.abs(lat)>85.051129?'Coordinate retained; the map view stops at the Mercator latitude limit.':'Coordinate shown without rounding your input.';
}
