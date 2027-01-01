import {BY_CARD} from './camera';
import {useEffect} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import type {Selection} from './selection';

export type Bounds=[[number,number],[number,number]];
/** The smallest box around every position in the geometries, or null where there is none. */
export function boundsOf(coordinates:unknown[]):Bounds|null{
 let box:Bounds|null=null;
 const add=(value:unknown)=>{
  if(!Array.isArray(value))return;
  if(typeof value[0]!=='number'){value.forEach(add);return;}
  const [x,y]=value as [number,number];
  box=box?[[Math.min(box[0][0],x),Math.min(box[0][1],y)],[Math.max(box[1][0],x),Math.max(box[1][1],y)]]:[[x,y],[x,y]];
 };
 add(coordinates);return box;
}
type Projected={getPadding():{top?:number;left?:number;right?:number;bottom?:number};getContainer():{clientWidth:number;clientHeight:number};
 project(at:[number,number]):{x:number;y:number};easeTo(options:{center:[number,number];duration:number},data:object):unknown};
const MARGIN=16;
/** Whether some of the box shows in the part of the map that is free, which the camera's padding says and the sheet keeps current. */
function shows(map:Projected,[[west,south],[east,north]]:Bounds){
 const corners=([[west,south],[east,south],[east,north],[west,north]] as [number,number][]).map(at=>map.project(at));
 const xs=corners.map(p=>p.x),ys=corners.map(p=>p.y),{top=0,left=0,right=0,bottom=0}=map.getPadding(),{clientWidth,clientHeight}=map.getContainer();
 return Math.max(...xs)>=left+MARGIN&&Math.min(...xs)<=clientWidth-right-MARGIN&&Math.max(...ys)>=top+MARGIN&&Math.min(...ys)<=clientHeight-bottom-MARGIN;
}
/** Brings the box to the middle of the free map, only if none of it shows there now. MapLibre jumps instead of easing under reduced motion. */
export function uncover(map:Projected,box:Bounds){
 if(shows(map,box))return;
 const [[west,south],[east,north]]=box;
 map.easeTo({center:[(west+east)/2,(south+north)/2],duration:500},BY_CARD);
}
/** Brings the first of the pins to the middle of the free map, unless one of them shows there now. */
export function uncoverOne(map:Projected,pins:readonly [number,number][]){
 const boxes=pins.map(([x,y]):Bounds=>[[x,y],[x,y]]);
 if(boxes.length&&!boxes.some(box=>shows(map,box)))uncover(map,boxes[0]);
}
/** Once for each selection that is shown: a later pan or drag of the sheet is the visitor's own. */
export function useUncover(map:MapGL|null,selection:Selection|null,shown:boolean){
 useEffect(()=>{
  if(!map||!selection||!shown)return;
  // The sheet reports its new height, and the camera takes its padding, just after the level opens.
  const timer=setTimeout(()=>{
   const pieces=map.getSource('basemap')?map.querySourceFeatures('basemap',{sourceLayer:selection.layer,filter:['==',['get','feature_ref'],selection.ref]}):[];
   const box=boundsOf(pieces.length?pieces.map(f=>'coordinates' in f.geometry?f.geometry.coordinates:[]):[selection.at]);
   if(box)uncover(map,box);
  },250);
  return ()=>clearTimeout(timer);
 },[map,selection,shown]);
}
