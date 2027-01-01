import {useEffect,useRef,useState} from 'react';
import {whenWords} from '@labouffe/ui/services';
import {LABEL} from '../shell/copy';
import type {BookingLine,MapsServices} from './api';
import type {Visit} from './kept';
import {viewerZone} from './usePageSeen';

const AGAIN_MS=30_000;
type Row=BookingLine&{unread:number};
type Question={id:string;name:string;at:string;unread:number};
/** The way back to a booking and its chat, and to a question that was asked before booking, with what the other one wrote since. Trouble here is not worth a message: the
 * list is asked for again, and the search above it works on its own. */
export function YourBookings({services,shown,onOpen}:{services:Pick<MapsServices,'bookings'|'chats'>;shown:boolean;onOpen:(visit:Visit)=>void}){
 const [rows,setRows]=useState<Row[]>([]),[questions,setQuestions]=useState<Question[]>([]),newest=useRef(0);
 useEffect(()=>{
  if(!shown)return;
  const look=async()=>{
   const token=++newest.current,[coming,inbox]=await Promise.all([services.bookings(false,0),services.chats.inbox()]);
   if(token!==newest.current)return;
   if(inbox.ok)setQuestions(inbox.value.chats.flatMap(c=>c.sessionType==='SERVICE_ENQUIRY'&&c.otherPart==='PROVIDER'?[{id:c.referenceId,name:c.otherName??LABEL.provider,at:c.at,unread:c.unread}]:[]));
   if(!coming.ok)return;
   const unread=new Map(inbox.ok?inbox.value.chats.filter(c=>c.sessionType==='SERVICE_BOOKING').map(c=>[c.referenceId,c.unread]):[]);
   setRows(coming.value.bookings.map(b=>({...b,unread:unread.get(b.id)??0})));
  };
  void look();const timer=setInterval(()=>void look(),AGAIN_MS);
  return()=>{newest.current++;clearInterval(timer);};
 },[services,shown]);
 return <>
  {!!rows.length&&<section aria-label={LABEL.yourBookings}><h2>{LABEL.yourBookings}</h2><ul className="your-bookings">{rows.map(b=><li key={b.id}><button type="button" onClick={()=>onOpen({booking:b.id})}>
  <span>{b.serviceName}<small>{b.providerName&&b.providerName+', '}{whenWords(b.startsAt,b.timeZone)}</small></span><Unread count={b.unread}/></button></li>)}</ul></section>}
  {!!questions.length&&<section aria-label={LABEL.yourQuestions}><h2>{LABEL.yourQuestions}</h2><ul className="your-bookings">{questions.map(q=><li key={q.id}><button type="button" onClick={()=>onOpen({enquiry:q.id,name:q.name})}>
  <span>{q.name}<small>{whenWords(q.at,viewerZone())}</small></span><Unread count={q.unread}/></button></li>)}</ul></section>}
 </>;
}
const Unread=({count}:{count:number})=>count>0?<strong><span className="visually-hidden">{LABEL.messagesNew}: </span>{count}</strong>:null;
