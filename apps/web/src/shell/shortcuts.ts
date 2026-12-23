import {useEffect,useRef} from 'react';

export type Shortcut='search'|'layers'|'locate'|'pin'|'help';
const KEYS=new Map<string,Shortcut>([['/','search'],['l','layers'],['g','locate'],['p','pin'],['?','help']]);
type Target={tagName?:string;isContentEditable?:boolean}|null;
export type Press={key:string;ctrlKey:boolean;metaKey:boolean;altKey:boolean;repeat:boolean;isComposing:boolean;defaultPrevented:boolean;target:Target};

/** Whether a key press there is typing. */
export const typing=(target:Target)=>!!target&&(target.isContentEditable===true||['INPUT','TEXTAREA','SELECT'].includes(target.tagName??''));
/** What a key press asks for, or null. All are single characters, so all can be switched off (WCAG 2.1.4).
 * Arrows, + and - belong to the map itself, and Escape to the sheet's levels. */
export function shortcut(press:Press,enabled:boolean,dialogOpen:boolean):Shortcut|null{
 if(!enabled||dialogOpen||press.ctrlKey||press.metaKey||press.altKey||press.repeat||press.isComposing||press.defaultPrevented||typing(press.target))return null;
 return KEYS.get(press.key.toLowerCase())??null;
}

/** A choice about this browser's keyboard, not about its visitor. */
const STORED='maps.single-key-shortcuts.v1';
export function singleKeys():boolean{try{return localStorage.getItem(STORED)!=='off';}catch{return true;}}
export function keepSingleKeys(on:boolean){try{localStorage.setItem(STORED,on?'on':'off');}catch{/* storage disabled: the choice lasts for this page */}}

export const DIALOG='dialog[open],[aria-modal=true]';
export function useShortcuts(actions:Record<Shortcut,()=>void>,enabled:boolean){
 const latest=useRef({actions,enabled});latest.current={actions,enabled};
 useEffect(()=>{
  const pressed=(event:KeyboardEvent)=>{
   const {actions,enabled}=latest.current,action=shortcut(event as unknown as Press,enabled,!!document.querySelector(DIALOG));
   if(action){event.preventDefault();actions[action]();}
  };
  window.addEventListener('keydown',pressed);return()=>window.removeEventListener('keydown',pressed);
 },[]);
}
