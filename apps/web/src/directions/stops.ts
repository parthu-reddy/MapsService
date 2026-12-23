import {coordinate} from '../map/model';
import type {Endpoint} from '../map/discovery';
import {LABEL} from '../shell/copy';

export type StopRow={key:number;endpoint:Endpoint|null;text:string};
export const MAX_STOPS=16;
type Rows=readonly StopRow[];
const has=(rows:Rows,i:number)=>Number.isInteger(i)&&i>=0&&i<rows.length;
function change(rows:Rows,i:number,endpoint:Endpoint|null,text:string):Rows{
 if(!has(rows,i)||rows[i].endpoint===endpoint&&rows[i].text===text)return rows;
 return rows.map((r,j)=>j===i?{key:r.key,endpoint,text}:r);
}
export const emptyStops=():Rows=>[{key:0,endpoint:null,text:''},{key:1,endpoint:null,text:''}];
export const setStop=(rows:Rows,index:number,endpoint:Endpoint)=>change(rows,index,endpoint,endpoint.label);
/** Typed text no longer describes the chosen endpoint, so the endpoint goes. */
export const typeStop=(rows:Rows,index:number,text:string)=>has(rows,index)&&rows[index].text!==text?change(rows,index,null,text):rows;
export function addStop(rows:Rows):Rows{
 if(rows.length>=MAX_STOPS)return rows;
 return [...rows.slice(0,-1),{key:Math.max(...rows.map(r=>r.key))+1,endpoint:null,text:''},...rows.slice(-1)];
}
export function removeStop(rows:Rows,index:number):Rows{
 if(rows.length<=2)return change(rows,index,null,'');
 return has(rows,index)?rows.filter((_,j)=>j!==index):rows;
}
export function moveStop(rows:Rows,from:number,to:number):Rows{
 if(!has(rows,from)||!has(rows,to)||from===to)return rows;
 const next=[...rows];next.splice(to,0,...next.splice(from,1));return next;
}
export const swapStops=(rows:Rows):Rows=>[...rows].reverse();
export const complete=(rows:Rows)=>rows.every(r=>r.endpoint!==null);
/** A stop moved on the map. One that began at a saved place still tells where that is. */
export function dragged(point:readonly [number,number],from?:Endpoint|null):Endpoint{
 return {label:LABEL.droppedPin,id:'coordinate',point:coordinate(point[0].toFixed(7),point[1].toFixed(7)),...(from?.saved?{saved:true}:{})};
}
