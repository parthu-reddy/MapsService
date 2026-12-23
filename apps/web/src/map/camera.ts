import type {Theme,View} from './model';
import type {Space} from '../shell/space';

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

type Padded={getPadding():Partial<Space>;getContainer():{clientWidth:number;clientHeight:number};unproject(point:[number,number]):{lng:number;lat:number};
 jumpTo(options:{padding:Space;center?:{lng:number;lat:number}},data:object):unknown};
const ROOM={makingRoom:true};
/** Whether a map event comes from keepClear, and so says nothing about what the visitor wants. */
export const madeRoom=(event:object)=>'makingRoom' in event;
/** Tells the map which part of it is free, so every camera move aims there. The picture stays where it is, except on a map
 * that has not been given its space yet (`fresh`): that one was built for a centre, which belongs in the free part. */
export function keepClear(map:Padded,space:Space,fresh:boolean){
 const now=map.getPadding();
 if((['top','left','right','bottom'] as const).every(side=>(now[side]??0)===space[side]))return;
 const {clientWidth,clientHeight}=map.getContainer();
 const middle:[number,number]=[(space.left+clientWidth-space.right)/2,(space.top+clientHeight-space.bottom)/2];
 map.jumpTo(fresh?{padding:space}:{padding:space,center:map.unproject(middle)},ROOM);
}
