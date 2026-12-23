type Lines={getLayer(id:string):unknown;queryRenderedFeatures(at:[number,number],options:{layers:string[]}):{properties:Record<string,unknown>}[]};
/** The alternative route whose grey line is at this point, or null. A press there chooses that route and nothing under it.
 * Where the selected line runs over a grey one, the press is not the grey one's. */
export function otherRouteAt(map:Lines,{x,y}:{x:number;y:number}):string|null{
 if(!map.getLayer('directions-others-hit')||map.queryRenderedFeatures([x,y],{layers:['directions-selected-casing']}).length)return null;
 const hit=map.queryRenderedFeatures([x,y],{layers:['directions-others-hit']})[0];
 return hit?String(hit.properties.route_id):null;
}

export const LONG_PRESS_MS=500,SLOP=8;
export type Pointer={pointerId:number;pointerType:string;isPrimary:boolean;button:number;clientX:number;clientY:number};
type Clock={set:(run:()=>void,ms:number)=>unknown;clear:(timer:unknown)=>void};
const CLOCK:Clock={set:(run,ms)=>setTimeout(run,ms),clear:timer=>clearTimeout(timer as ReturnType<typeof setTimeout>)};

/** Both ways a press asks for a pin, as one: a held finger or pen, and the browser's context menu (a right-click, or the
 * long press that Android reports itself). One gesture drops one pin, and is then no tap. A held mouse button is left
 * alone, so a slow click still selects. */
export function dropGesture<At>(drop:(at:At)=>void,allowed:()=>boolean,clock:Clock=CLOCK){
 let press:{id:number;x:number;y:number;timer:unknown}|null=null,dropped=false;
 const stop=()=>{if(press)clock.clear(press.timer);press=null;};
 const once=(at:At)=>{stop();if(dropped||!allowed())return;dropped=true;drop(at);};
 return {
  stop,
  /** `at` is the place under the pointer, or null for a press elsewhere. A second finger ends the first one's press. */
  down(p:Pointer,at:At|null){
   stop();if(!p.isPrimary)return;
   dropped=false;
   if(at===null||p.pointerType==='mouse'||p.button!==0||!allowed())return;
   press={id:p.pointerId,x:p.clientX,y:p.clientY,timer:clock.set(()=>once(at),LONG_PRESS_MS)};
  },
  move(p:Pointer){if(press&&p.pointerId===press.id&&Math.hypot(p.clientX-press.x,p.clientY-press.y)>SLOP)stop();},
  /** The finger lifted, or the browser took the gesture over. */
  up(p:Pointer){if(press&&p.pointerId===press.id)stop();},
  contextmenu:once,
  /** A key starts a gesture of its own, such as the context menu key or a click by Enter. */
  key(){dropped=false;},
  swallowsClick:()=>dropped
 };
}

export type Pin={point:[number,number];sequence:number;saved?:boolean};
/** A dropped pin, to about a tenth of a metre. `sequence` tells a newer pin from an older one at the same place;
 * `saved` marks one of the account's own places. */
export function droppedPin(lng:number,lat:number,sequence:number,saved=false):Pin{
 return {point:[Number(lng.toFixed(6)),Number(lat.toFixed(6))],sequence,...(saved?{saved}:{})};
}
