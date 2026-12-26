/** Two things the page can do that nothing on it shows, and the words to read before the first trip. Each is told once on this device, until it is dismissed or done. */
export type Hint='press-hold'|'drag-stop'|'trip-and-voice';
const STORED='maps.hints-seen.v1';
function seen():string[]{
 // Without storage the page could not tell that a hint was dismissed, and would tell it on every visit. That is right only for the words
 // about safety.
 try{const kept:unknown=JSON.parse(localStorage.getItem(STORED)??'[]');return Array.isArray(kept)?kept.filter(k=>typeof k==='string'):[];}catch{return ['press-hold','drag-stop'];}
}
export const hintWanted=(hint:Hint)=>!seen().includes(hint);
export function hintDone(hint:Hint){
 const before=seen();if(before.includes(hint))return;
 try{localStorage.setItem(STORED,JSON.stringify([...before,hint]));}catch{/* storage disabled or full: told again */}
}
