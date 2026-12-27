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
/** Why sharing is paused, in words for the visitor, or nothing. A fix pauses it for the life of the tab: clearing the
 * location does not undo that, and only a new tab or a reload does. */
export function shareReason(state:{privateFocus:boolean;sensitiveLocation:boolean;locating:boolean}):string{
 if(state.privateFocus)return 'Share is paused while the map shows a private selection.';
 if(state.locating)return 'Share is paused while your location is being found.';
 return state.sensitiveLocation?'Share is paused in this tab because your location was used. Open the map in a new tab to share.':'';
}

type Padded={getPadding():Partial<Space>;getContainer():{clientWidth:number;clientHeight:number};unproject(point:[number,number]):{lng:number;lat:number};
 resize(data:object):unknown;jumpTo(options:{padding:Space;center?:{lng:number;lat:number};zoom?:number;bearing?:number;pitch?:number},data?:object):unknown};
/** The size a map had when it was last told its free part; a map not told yet has none. */
export type Given={map:object;width:number;height:number}|null;
const ROOM={makingRoom:true};
/** Whether a map event comes from keepClear, and so says nothing about what the visitor wants. */
export const madeRoom=(event:object)=>'makingRoom' in event;
/** What `uncover` sends with its camera move. */
export const BY_CARD={uncovering:true};
/** Whether a map event comes from uncover. The visitor chose a feature and went nowhere, so the list it may have come from stays. */
export const uncovered=(event:object)=>'uncovering' in event;
/** The place in the middle of a part of the map, as it is drawn now. */
const middleOf=(map:Pick<Padded,'getContainer'|'unproject'>,space:Space)=>{
 const {clientWidth:width,clientHeight:height}=map.getContainer();
 return map.unproject([(space.left+width-space.right)/2,(space.top+height-space.bottom)/2]);
};
/** To a centimetre: the way there and back through the screen leaves noise far behind the point. */
const near=(degrees:number)=>Number(degrees.toFixed(7));
/** The view to remember or to share: the one that shows this same picture where only `space` is free. A page opens without the
 * card that is over the map now, unless it opens with a place; the camera's own centre would then move the map by half a card. */
export function opening(map:Pick<Padded,'getContainer'|'unproject'>|null,view:View,space:Space):View{
 if(!map)return view;
 const {lng,lat}=middleOf(map,space);return {...view,lon:near(Math.abs(lng)>180?((lng+180)%360+360)%360-180:lng),lat:near(lat)};
}
/** Tells the map which part of it is free, so every camera move aims there, and returns the size it did that for. The
 * picture stays where it is while only the sheet moves. A map that has not been given its space yet, or whose own size has
 * changed since, keeps its centre instead, now in the middle of the new free part: a turned phone or a narrower window
 * shows the same place. The map notices its new size late, so it is measured first. */
export function keepClear(map:Padded,space:Space,given:Given):Given{
 const now=map.getPadding(),{clientWidth:width,clientHeight:height}=map.getContainer(),known=given?.map===map,resized=known&&(given.width!==width||given.height!==height);
 if(resized)map.resize(ROOM);
 if(!(['top','left','right','bottom'] as const).every(side=>(now[side]??0)===space[side])){
  map.jumpTo(known&&!resized?{padding:space,center:middleOf(map,space)}:{padding:space},ROOM);
 }
 return {map,width,height};
}
/** A camera and the free part of the map it was centred on. One without the other is another picture. */
export type Kept={view:View;space:Space};
/** Shows a kept picture again, whatever covers the map now. */
export function putBack(map:Padded,{view,space}:Kept,given:Given):Given{
 const now=map.getPadding() as Space;
 map.jumpTo({padding:space,center:{lng:view.lon,lat:view.lat},zoom:view.zoom,bearing:view.bearing,pitch:view.pitch});
 return keepClear(map,now,given);
}
