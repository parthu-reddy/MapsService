import type {Map as MapGL} from 'maplibre-gl';

/** The name of the mark in the style, and of the small one that stays where marks are close together. */
export const BUSINESS_PIN='business-pin',BUSINESS_SMALL='business-small';
const WIDTH=30,HEIGHT=36,SMALL=14,RATIO=3;
function canvas(width:number,height:number){
 const element=document.createElement('canvas');element.width=width*RATIO;element.height=height*RATIO;
 const c=element.getContext('2d');c?.scale(RATIO,RATIO);
 return {c,data:()=>c!.getImageData(0,0,element.width,element.height)};
}
/** The outline of the mark: a square plate with a point at the bottom, where the other places have a disc. */
function plate(inset:number):Path2D{
 const path=new Path2D(),side=WIDTH-2*inset,foot=6-inset/2,middle=WIDTH/2;
 path.roundRect(inset,inset,side,side,8-inset);
 // The same way round as the square: against it, the part they share would be a hole.
 path.moveTo(middle+foot,WIDTH-inset-1);path.lineTo(middle,HEIGHT-inset*1.6);path.lineTo(middle-foot,WIDTH-inset-1);path.closePath();
 return path;
}
/** Draws the marks of the places that can be booked and adds them to the style. The shape and the calendar on it tell them
 * from the others, also for somebody who sees no colours. */
export function businessImages(map:Pick<MapGL,'hasImage'|'addImage'>,rim:string,fill:string){
 if(!map.hasImage(BUSINESS_PIN)){
  const {c,data}=canvas(WIDTH,HEIGHT);if(!c)return;
  c.fillStyle=rim;c.fill(plate(0));c.fillStyle=fill;c.fill(plate(1.75));
  // The calendar with its tick, on a grid of 24.
  c.translate(6.5,6);c.scale(17/24,17/24);c.strokeStyle=rim;c.lineWidth=2.3;c.lineCap='round';c.lineJoin='round';
  const mark=new Path2D('M8 2v4M16 2v4M3 10h18M9 16l2 2 4-4');mark.roundRect(3,4,18,18,2);c.stroke(mark);
  map.addImage(BUSINESS_PIN,data(),{pixelRatio:RATIO});
 }
 if(!map.hasImage(BUSINESS_SMALL)){
  const {c,data}=canvas(SMALL,SMALL);if(!c)return;
  c.fillStyle=rim;c.beginPath();c.roundRect(0,0,SMALL,SMALL,3.5);c.fill();
  c.fillStyle=fill;c.beginPath();c.roundRect(1.75,1.75,SMALL-3.5,SMALL-3.5,2);c.fill();
  c.strokeStyle=rim;c.lineWidth=1.6;c.beginPath();c.moveTo(4.4,7.2);c.lineTo(6.4,9.2);c.lineTo(9.8,5.4);c.stroke();
  map.addImage(BUSINESS_SMALL,data(),{pixelRatio:RATIO});
 }
}
