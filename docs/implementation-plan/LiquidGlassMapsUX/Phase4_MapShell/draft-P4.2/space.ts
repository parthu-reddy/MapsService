/** What the floating parts leave of the map, so a camera move lands where the visitor can see it. */
export type Space={top:number;left:number;right:number;bottom:number};
export const PILL_HEIGHT=56,EDGE=16,CARD_WIDTH=380;
/** Under this width the sheet comes up from the bottom; from it on, it is a card at the start edge. */
export const WIDE='(min-width: 768px)';
export const BELOW_PILL=EDGE+PILL_HEIGHT+12;

export function freeSpace(wide:boolean,sheetHeight:number,viewportHeight:number):Space{
 if(wide)return {top:0,left:EDGE+CARD_WIDTH,right:0,bottom:0};
 // A sheet that covers the map leaves nothing to aim at, so the camera then keeps the space the half sheet leaves.
 return {top:BELOW_PILL,left:0,right:0,bottom:Math.min(sheetHeight,Math.round(viewportHeight/2))};
}
