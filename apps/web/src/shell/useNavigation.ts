import {useCallback,useEffect,useLayoutEffect,useReducer,useRef,useState,type RefObject} from 'react';
import type {Detent} from '@labouffe/ui';
import {DIALOG,typing} from './shortcuts';
import {historyStep,HOME,levelOf,navigate,onSheet,readEntry,type Level} from './navigation';

/** The sheet's levels, mirrored in the browser's history so that a phone's Back button closes one, and the focus that
 * goes to a level's heading when it opens and back to whatever opened it when it closes. */
export function useNavigation(start:Level,heading:RefObject<HTMLElement|null>,
 /** What takes the focus where no sheet has a heading for it. */
 map:RefObject<HTMLElement|null>,
 /** Escape on the first level, where there is nothing to close. */
 escapedHome:()=>void,
 /** While this is set nothing closes a level: Back and Escape call it instead. A trip asks whether it is to end. */
 held:RefObject<(()=>void)|null>){
 const atHome=useRef(escapedHome);atHome.current=escapedHome;
 // After a reload the browser is still at the entry this page wrote, with the ones before it, so its stack is taken up again.
 const [entry]=useState(()=>readEntry(history.state));
 const [state,dispatch]=useReducer(navigate,start,level=>entry?navigate(HOME,{type:'restored',stack:entry}):navigate(HOME,{type:'open',level}));
 const {stack}=state,latest=useRef(stack);latest.current=stack;
 // The stack in the browser's current entry, and whether a step back that was asked for has yet to arrive.
 const written=useRef<readonly Level[]>(entry??HOME.stack),returning=useRef(false);
 const mirror=useCallback(()=>{
  // history.go() is not immediate: an entry pushed before it arrives would be the one it steps back from.
  if(returning.current)return;
  const step=historyStep(written.current,latest.current);
  if(!step)return;
  if('back' in step){returning.current=true;history.go(-step.back);return;}
  if('replace' in step){written.current=step.replace;history.replaceState({sheet:step.replace},'');return;}
  written.current=step.push;history.pushState({sheet:step.push},'');
 },[]);
 useEffect(()=>{
  if(!entry)history.replaceState({sheet:HOME.stack},'');
  const arrived=(event:PopStateEvent)=>{
   const entry=readEntry(event.state),asked=returning.current;returning.current=false;
   if(!entry)return;
   written.current=entry;
   // The browser has gone back already, so the levels are written again above where it is.
   if(!asked&&held.current){mirror();held.current();}
   else if(asked)mirror();else dispatch({type:'restored',stack:entry});
  };
  window.addEventListener('popstate',arrived);return()=>window.removeEventListener('popstate',arrived);
 },[mirror,entry]);
 useEffect(mirror,[stack,mirror]);

 // Inside the sheet the sheet answers Escape itself. From the map or the search bar it closes a level too, unless a
 // dialog over the page is what Escape is for.
 useEffect(()=>{
  const pressed=(event:KeyboardEvent)=>{
   if(event.key!=='Escape'||event.defaultPrevented||document.querySelector(DIALOG))return;
   if(held.current){if(!event.repeat)held.current();return;}
   if(latest.current.length===1&&!event.repeat&&!typing(event.target as HTMLElement|null))atHome.current();
   dispatch({type:'back'});
  };
  window.addEventListener('keydown',pressed);return()=>window.removeEventListener('keydown',pressed);
 },[]);

 const openers=useRef(new Map<Level,Element|null>()),shown=useRef(stack);
 useLayoutEffect(()=>{
  const before=shown.current;shown.current=stack;
  if(before===stack)return;
  const now=stack.at(-1)!;
  // The search field takes the focus itself, by a press or by its key.
  if(now==='search')return;
  const opened=stack.length>before.length||stack.length===before.length&&stack.length>1,closed=before[stack.length],opener=closed&&openers.current.get(closed);
  if(!opened&&opener instanceof HTMLElement&&opener!==document.body&&opener.isConnected&&opener.checkVisibility()){opener.focus({preventScroll:true});return;}
  (onSheet(now)?heading:map).current?.focus({preventScroll:true});
 },[stack,heading,map]);
 const open=useCallback((level:Level,instead=false)=>{
  // Focus never goes back to the search field, or it would open again.
  const from=document.activeElement;
  if(!latest.current.includes(level))openers.current.set(level,from?.matches('.search-bar input')?null:from);
  dispatch({type:'open',level,instead});
 },[]);
 return {level:levelOf(state),stack,depth:stack.length,detent:state.detent,open,
  back:useCallback(()=>dispatch({type:'back'}),[]),home:useCallback(()=>dispatch({type:'home'}),[]),
  setDetent:useCallback((detent:Detent)=>dispatch({type:'detent',detent}),[])};
}
