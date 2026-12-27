import type {Map as MapGL} from 'maplibre-gl';
import {GROUPS,type Glyph} from '../search/groups';

const SIZE=26,RATIO=3,OTHER:Glyph=[['path',{d:'M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0'}],['circle',{cx:'12',cy:'10',r:'3'}]];
/** The name of a group's mark in the style; the empty group is a place of no group. */
export const placeImage=(group:string)=>'place-'+group;
function outline(glyph:Glyph):Path2D{
 const path=new Path2D();
 for(const [tag,a] of glyph){
  const n=(key:string)=>Number(a[key]??0);
  if(tag==='path')path.addPath(new Path2D(a.d));
  else if(tag==='rect')path.roundRect(n('x'),n('y'),n('width'),n('height'),n('rx'));
  else{path.moveTo(n('cx')+n('r'),n('cy'));path.arc(n('cx'),n('cy'),n('r'),0,2*Math.PI);}
 }
 return path;
}
/** The marks of all groups, drawn here and added to the style: a disc in the group's colour with its glyph, rimmed so that
 * it stands clear of the map. The same shapes and colours as on the chips and in the lists. */
export function placeImages(map:Pick<MapGL,'hasImage'|'addImage'>,rim:string){
 for(const {value,colour,glyph} of [...GROUPS,{value:'',colour:'#1f5c4e',glyph:OTHER}]){
  const id=placeImage(value);if(map.hasImage(id))continue;
  const canvas=document.createElement('canvas');canvas.width=canvas.height=SIZE*RATIO;
  const c=canvas.getContext('2d');if(!c)return;
  c.scale(RATIO,RATIO);c.beginPath();c.arc(SIZE/2,SIZE/2,SIZE/2-.5,0,2*Math.PI);c.fillStyle=rim;c.fill();
  c.beginPath();c.arc(SIZE/2,SIZE/2,SIZE/2-2,0,2*Math.PI);c.fillStyle=colour;c.fill();
  const size=13;c.translate((SIZE-size)/2,(SIZE-size)/2);c.scale(size/24,size/24);c.strokeStyle='#ffffff';c.lineWidth=2.4;c.lineCap='round';c.lineJoin='round';c.stroke(outline(glyph));
  map.addImage(id,c.getImageData(0,0,canvas.width,canvas.height),{pixelRatio:RATIO});
 }
}
