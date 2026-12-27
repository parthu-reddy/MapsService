/** What the floating parts leave of the map, so a camera move lands where the visitor can see it. */
export type Space={top:number;left:number;right:number;bottom:number};
export const PILL_HEIGHT=56,EDGE=16,CARD_WIDTH=380;
const PIN_HALF=16,SOURCE_LINE=24;
/** Under this width the sheet comes up from the bottom; from it on, it is a card at the start edge. */
export const WIDE='(min-width: 768px)';
export const BELOW_PILL=EDGE+PILL_HEIGHT+12;

/** What is over the map: nothing, the sheet, by its height, or the open list of the search bar. */
export type Over={sheet:number;list:boolean};
export function freeSpace(wide:boolean,{sheet,list}:Over,viewportHeight:number):Space{
 if(wide)return {top:0,left:sheet||list?EDGE+CARD_WIDTH:0,right:0,bottom:0};
 // A phone's list hangs from the top and leaves the lower half, where the pins of the results are.
 if(list)return {top:Math.round(viewportHeight/2),left:0,right:0,bottom:0};
 // A sheet that covers the map leaves nothing to aim at, so the camera then keeps the space the half sheet leaves.
 return {top:BELOW_PILL,left:0,right:0,bottom:Math.min(sheet,Math.round(viewportHeight/2))};
}
/** Whether the sheet would cover a pin there: its own half, and above a bottom sheet also the source line and scale. */
export function underSheet(point:{x:number;y:number},space:Space,viewportHeight:number):boolean{
 return point.x<space.left+PIN_HALF||space.bottom>0&&point.y>viewportHeight-space.bottom-PIN_HALF-SOURCE_LINE;
}
