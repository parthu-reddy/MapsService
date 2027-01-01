import type {Detent} from '@labouffe/ui';

/** Every place the page can be. On `home` only the map is there, and on `search` the open search bar; every other level is
 * one the sheet shows. What a level shows lives in the map's hooks and the panels; this is only its name, so
 * nothing private can reach the browser's history, which keeps the names across a reload. */
export const LEVELS=['home','search','place','pin','pin-code','directions','layers','account','studio','services','provider','booking'] as const;
export type Level=typeof LEVELS[number];
/** Whether the sheet is there at all. */
export const onSheet=(level:Level)=>level!=='home'&&level!=='search';
export type Navigation={stack:readonly Level[];detent:Detent};
export type Move={type:'open';level:Level;/** The level takes the place of the one shown, which Back then passes over. */instead?:boolean}|{type:'back'}|{type:'home'}|{type:'detent';detent:Detent}
 /** The browser went to a history entry this page wrote. */
 |{type:'restored';stack:readonly Level[]};

/** How much of a phone's screen a level takes when it opens. */
const OPENS_AT:Record<Level,Detent>={home:'peek',search:'half',place:'half',pin:'half','pin-code':'half',directions:'half',layers:'half',account:'full',studio:'half',services:'half',provider:'half',booking:'full'};
/** The level that shows what a shared link or this tab's last view selected. */
export const levelFor=(selection?:{pin?:unknown;search?:unknown;tile?:unknown;provider?:unknown}):Level=>selection?.provider?'provider':selection?.tile?'place':selection?.pin?'pin-code':selection?.search?'place':'home';

const at=(stack:readonly Level[]):Navigation=>({stack,detent:OPENS_AT[stack.at(-1)!]});
export const HOME=at(['home']);
export const levelOf=(state:Navigation):Level=>state.stack.at(-1)!;
export const sameStack=(a:readonly Level[],b:readonly Level[])=>a.length===b.length&&a.every((level,i)=>level===b[i]);

export function navigate(state:Navigation,move:Move):Navigation{
 const {stack}=state;
 switch(move.type){
  case 'detent':return move.detent===state.detent?state:{stack,detent:move.detent};
  case 'home':return stack.length===1?state:HOME;
  case 'back':return stack.length===1?state:at(stack.slice(0,-1));
  case 'restored':return sameStack(stack,move.stack)?state:at(move.stack);
  case 'open':{
   // A level that is already open further down is returned to, so Back never walks through the same one twice.
   const open=stack.indexOf(move.level);
   if(move.instead&&open<0&&stack.length>1)return at([...stack.slice(0,-1),move.level]);
   // A provider that was there before the list opens from it again, so that Back leads to the list.
   if(open<0&&move.level==='services'&&stack.includes('provider'))return at(['home','services']);
   if(open<0)return at([...stack,move.level]);
   if(open<stack.length-1)return at(stack.slice(0,open+1));
   return state.detent==='peek'?at(stack):state;
  }
 }
}

/** What the browser's history needs after a move: a new entry, another name for this one, some steps back, or nothing. */
export function historyStep(before:readonly Level[],after:readonly Level[]):{push:readonly Level[]}|{replace:readonly Level[]}|{back:number}|null{
 if(sameStack(before,after))return null;
 if(before.length>1&&before.length===after.length&&sameStack(before.slice(0,-1),after.slice(0,-1)))return {replace:after};
 return before.length>after.length&&sameStack(before.slice(0,after.length),after)?{back:before.length-after.length}:{push:after};
}
/** The stack in a history entry, or null for an entry this page did not write. */
export function readEntry(state:unknown):Level[]|null{
 const stack=typeof state==='object'&&state!==null&&'sheet' in state?state.sheet:null;
 return Array.isArray(stack)&&stack[0]==='home'&&new Set(stack).size===stack.length&&stack.every(level=>LEVELS.includes(level))?stack as Level[]:null;
}
