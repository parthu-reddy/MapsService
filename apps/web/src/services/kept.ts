import type {BookingDraft,SavedPlace} from '@labouffe/ui/services';
// What this tab keeps so that a sign-in, a reload or "Back" loses nothing. It ends with the tab, with a sign-out, and when
// somebody else signs in. A booking that was typed is kept under the account that typed it; a link never holds any of it.
const NOTE='maps.services.v1:',DRAFT='maps.service-draft.v1:';
const ID=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/,INSTANT=/^[0-9T:.Z+-]{10,40}$/;
/** What the booking level shows: a service of a provider to book, or a booking or a question that is there already. */
export type Visit={provider?:string;offering?:string;startsAt?:string;/** All free times first. */chooseTime?:boolean;booking?:string;enquiry?:string;/** A question to the provider, which opens a chat. */ask?:boolean;/** Whom the question went to. */name?:string};
/** `waits`: a sign-in was asked for on the way there, so it opens by itself afterwards. `by`: whose it is, once known. */
export type Note=Visit&{waits?:boolean;by?:string};
const place=(kind:string)=>kind+location.pathname;

export function readNote():Note|null{
 try{
  const kept:unknown=JSON.parse(sessionStorage.getItem(place(NOTE))??'null');
  if(typeof kept!=='object'||kept===null)return null;
  const {provider,offering,startsAt,booking,enquiry,chooseTime,ask,name,waits,by}=kept as Record<string,unknown>,fits=(v:unknown,rule:RegExp)=>v===undefined||typeof v==='string'&&rule.test(v);
  if(![provider,offering,booking,enquiry].every(v=>fits(v,ID))||!fits(startsAt,INSTANT)||[by,name].some(v=>v!==undefined&&typeof v!=='string'))return null;
  return {provider,offering,startsAt,booking,enquiry,chooseTime:chooseTime===true,ask:ask===true,name,waits:waits===true,by} as Note;
 }catch{return null;}
}
export function keepNote(note:Note|null){
 try{if(note)sessionStorage.setItem(place(NOTE),JSON.stringify(note));else sessionStorage.removeItem(place(NOTE));}catch{/* storage disabled: the page still holds it */}
}
const draftKey=(person:string,offering:string)=>place(DRAFT)+':'+person+':'+offering;
/** Drops what was typed by anybody but `person`, or by everybody. */
export function dropDrafts(person?:string){
 try{for(const key of Object.keys(sessionStorage))if(key.startsWith(place(DRAFT)+':')&&!(person&&key.startsWith(draftKey(person,''))))sessionStorage.removeItem(key);}catch{/* nothing is kept without storage */}
}
/** What was typed, and the point of the map that was taken for the visit. */
export type Typed={draft?:BookingDraft;point?:SavedPlace};
export function loadTyped(person:string,offering:string):Typed{
 try{
  // Somebody else may have signed in from another tab, which cannot reach what this one keeps.
  dropDrafts(person);
  const kept:unknown=JSON.parse(sessionStorage.getItem(draftKey(person,offering))??'null');
  return typeof kept==='object'&&kept?kept as Typed:{};
 }catch{return {};}
}
export function saveTyped(person:string,offering:string,typed:Typed|null){
 try{if(typed)sessionStorage.setItem(draftKey(person,offering),JSON.stringify(typed));else sessionStorage.removeItem(draftKey(person,offering));}catch{/* it lives as long as the page */}
}
