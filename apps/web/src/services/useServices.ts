import {useCallback,useEffect,useRef,useState} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import type {BusinessPlace} from '../map/business-places';
import type {PublicSelection} from '../map/model';
import {aimAtMiddle,servicePin} from '../map/pin-marker';
import {signedOutMeanwhile} from '../auth-lifecycle';
import {discardsAccountWork} from '../session-controller';
import {usePrivateScope,useSession} from '../Session';
import type {useNavigation} from '../shell/useNavigation';
import {dropDrafts,keepNote,readNote,type Visit} from './kept';

/** The provider on the card. Its name and point come with the pin or the row that was pressed, or else with its profile. */
export type Chosen={id:string;name:string;point?:[number,number];/** They travel, so the point only says about where. */rough?:boolean};

type Late={provider?:string;booking:string;words:string};
/** The services part of the page that is there before its screens are: which provider is chosen, which booking is open and
 * whose it is. Its screens and everything they load come when they are first opened (LazyServices). */
export function useServices({map,start,onSelection,navigation,signIn}:{map:MapGL|null;start:PublicSelection|undefined;/** The public reference that a link and the kept view carry. */onSelection:(provider:string|undefined)=>void;navigation:ReturnType<typeof useNavigation>;signIn:()=>void}){
 const {stack,level,open,back}=navigation,{session,checking}=useSession();
 const [provider,setProvider]=useState<Chosen|null>(()=>{const id=start?.provider??(stack.includes('provider')||stack.includes('booking')?readNote()?.provider:undefined);return id?{id,name:''}:null;});
 const [visit,setVisit]=useState<Visit|null>(()=>stack.includes('booking')?readNote():null);
 /** The search of the open list, in place of the copy, or null while there is none. */
 const [live,setLive]=useState<readonly BusinessPlace[]|null>(null);
 /** The provider somebody wanted to ask before the sign-in. */
 const [asking,setAsking]=useState<string|null>(null);
 /** A booking that was made while nobody was looking at its steps. */
 const [late,setLate]=useState<Late|null>(null);
 /** Somebody chooses a point by moving the map. */
 const [aiming,setAiming]=useState(false);
 useEffect(()=>map&&aiming?aimAtMiddle(map):undefined,[map,aiming]);
 const on=stack.includes('services'),carded=stack.includes('provider'),booked=stack.includes('booking');

 // Whose work this is. While it is not known, as offline or when a check fails, it is hidden and kept, as saved places are; a
 // tab that comes back shows it until the check has answered. The end of the session takes it off the
 // page, and what was typed waits for the same account; a sign-out or another account ends it.
 const now=session?.authenticated?session.subject??null:null,[held,setHeld]=useState<string|null>(null);
 /** Who was here last. It outlives the end of the session, so that what waits for a sign-in waits for them. */
 const known=useRef<string|undefined>(undefined);
 useEffect(()=>{if(now){setHeld(now);known.current=now;dropDrafts(now);}},[now]);
 usePrivateScope({validate:async()=>{},clear:reason=>{
  if(!discardsAccountWork(reason))return;
  setHeld(null);
  if(reason!=='authority_changed'){known.current=undefined;dropDrafts();keepNote(null);setAsking(null);setLate(null);setVisit(null);if(level==='booking')back();}
 }},'service_booking');
 // A page that is loaded after a sign-out in another tab was not there to hear of it.
 const out=!!session&&!now;
 useEffect(()=>{if(out)void signedOutMeanwhile().then(signedOut=>{if(!signedOut)return;known.current=undefined;dropDrafts();if(readNote()?.by){keepNote(null);setVisit(null);}});},[out]);
 const person=now??held;

 const book=useCallback((next:Visit)=>{keepNote({...next,by:now??undefined});setLate(old=>old&&next.booking===old.booking?null:old);setVisit(next);open('booking');},[now,open]);
 /** Goes on to a booking, or to the sign-in first and then there. */
 const goOn=useCallback((next:Visit)=>{if(now)book(next);else{
  // It waits for whoever was here last, also when the page was loaded anew in between.
  keepNote({...next,waits:true,by:known.current??readNote()?.by});signIn();}},[now,book,signIn]);
 /** The same visit has come further: a time went into the draft, or it is booked. Nothing opens or closes. */
 const settle=useCallback((next:Visit)=>{keepNote({...next,by:known.current});setVisit(old=>old&&(['offering','startsAt','chooseTime','booking','enquiry'] as const).every(key=>old[key]===next[key])?old:next);},[]);
 const list=useCallback(()=>open('services'),[open]);
 const show=useCallback((next:Chosen,instead=false)=>{
  // What waited for a sign-in was meant for the provider before.
  if(readNote()?.provider!==next.id)keepNote(null);
  setAsking(null);
  setProvider(old=>old?.id===next.id?{...old,...next}:next);open('provider',instead);},[open]);
 /** A booking was answered after its steps were gone. It is told on the provider's page, and what waits for a sign-in leads
  * to it, so that nobody books twice. */
 const arrived=useCallback((by:string,provider:string|undefined,offering:string,booking:string,words:string)=>{
  if(known.current!==by)return;
  const note=readNote(),visit={provider,booking};
  if(note?.offering===offering){keepNote({...visit,waits:note.waits,by});setVisit(old=>old?.offering===offering?visit:old);}
  setLate({...visit,words});
 },[]);
 /** The profile has arrived: a link or a reload knew only the id. */
 const learn=useCallback((next:Chosen)=>setProvider(old=>old?.id===next.id&&(old.name!==next.name||String(old.point)!==String(next.point)||old.rough!==next.rough)?next:old),[]);

 // After the sign-in the page is loaded anew, with the provider of the kept view.
 useEffect(()=>{
  const note=readNote();if(!now||!note)return;
  // The note of an open booking belongs to one account.
  if(note.by&&note.by!==now){keepNote(null);dropDrafts(now);setVisit(null);return;}
  if(!note.waits)return;
  if(note.provider){const id=note.provider;setProvider(old=>old??{id,name:''});open('provider');}
  if(note.ask){keepNote({provider:note.provider});setAsking(note.provider??null);return;}
  const {waits:_,by:__,...next}=note;book(next);
 },[now,open,book]);

 const shown=carded||booked,wasShown=useRef(shown);
 useEffect(()=>{if(wasShown.current&&!shown){setProvider(null);keepNote(null);}wasShown.current=shown;},[shown]);
 // A link shows what is on top: a place that was opened over the provider, and not the provider beneath it.
 const id=level==='place'||level==='pin-code'?undefined:provider?.id;
 useEffect(()=>onSelection(id),[id]);
 // Once the booking itself is on the screen it has been told.
 useEffect(()=>{if(now&&level==='booking'&&late&&visit?.booking===late.booking)setLate(null);},[now,level,late,visit]);
 const wasBooked=useRef(booked);
 useEffect(()=>{if(wasBooked.current&&!booked){setVisit(null);if(!readNote()?.waits)keepNote(null);}wasBooked.current=booked;},[booked]);
 useEffect(()=>{if(!on)setLive(null);},[on]);
 // A reload or the browser's Forward can name a level when there is nothing to show in it.
 useEffect(()=>{if(level==='provider'&&!provider||level==='booking'&&!visit)back();},[level,provider,visit,back]);
 const lon=provider?.point?.[0],lat=provider?.point?.[1];
 useEffect(()=>{if(!map||lon===undefined||lat===undefined)return;const marker=servicePin(map,[lon,lat]);return()=>{marker.remove();};},[map,lon,lat]);
 return {on,provider,show,learn,visit,book,goOn,settle,list,live,setLive,aiming,setAiming,asking,setAsking,late,arrived,person,/** Somebody's work is there, and it is not known now whether it may be seen. */hidden:!now&&!!held,signedIn:!!now,/** It is not known yet who this is, as after a reload. */unsure:!person&&checking};
}
export type Services=ReturnType<typeof useServices>;
