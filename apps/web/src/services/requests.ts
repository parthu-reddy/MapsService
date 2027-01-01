// Maps' side of the services screens: its own server is asked, never the Food Delivery site. Each call gives an answer that
// can be shown and never throws.
import type {Answer,Booking,FreeTimes,Provider,SearchPage,ServiceCategory,ServiceChats,ServiceChatHistory,ServiceChatMessage,ServiceChatSession,ChatFile,ChatInbox,VisitPlace} from '@labouffe/ui/services';
import {boundedResponse} from '../net/read-bounded';
import {COPY,LABEL} from '../shell/copy';
import {anySignal} from '../signals';
import type {BookingLine,MapsServices,ServicesPort,WorkPhoto} from './api';
import * as check from './checks';

const ROOT=import.meta.env.BASE_URL+'api/v1/',MARKET='marketplace/',CHAT='chat/sessions/',BYTES=2<<20;
const READ_MS=10_000,COMMAND_MS=20_000,FILE_MS=80_000,FREE_DAYS=14,CHANNEL='MAPS';
const say=COPY.services;
type Refused=Extract<Answer<never>,{ok:false}>;
type Ask={/** Somebody who is signed in. */person?:boolean;body?:unknown;/** A command that says everything by its path. */empty?:boolean;file?:FormData;query?:Record<string,string|number|boolean|undefined>;good:check.Check};

/** A code is the server's definite answer. Without one it is not known what became of a command, and the same request may be
 * sent again. So trouble on the way never carries one. */
function refused(status:number,answer:{errorCode?:unknown;code?:unknown;message?:unknown;data?:unknown}|undefined):Refused{
 const {errorCode,message,data}=answer??{};
 if(status===401||status===403&&typeof errorCode!=='string')return {ok:false,words:say.signInAgain};
 if(status===429)return {ok:false,words:say.tooMany};
 if(status>=500)return {ok:false,words:say.down};
 if(typeof errorCode!=='string')return {ok:false,words:say.failed};
 return {ok:false,code:errorCode,words:typeof message==='string'&&message.trim()&&message.length<400?message:say.failed,
  ...(typeof data==='object'&&data?{fields:Object.fromEntries(Object.entries(data).filter(([,v])=>typeof v==='string')) as Record<string,string>}:{})};
}

export function createServices(site:ServicesPort):MapsServices{
 let offset=0;
 /** The first free times that the open answers told, for a visitor who may not ask for all of them yet. */
 const told=new Map<string,{zone:string;starts:string[]}>();
 return from(site);

 function from(port:ServicesPort):MapsServices{
 const signedIn=()=>!!port.getSnapshot().session?.authenticated;

 async function send<T>(path:string,{person,body,empty,file,query,good}:Ask):Promise<Answer<T>>{
  const started=performance.now(),command=empty||body!==undefined||!!file,log=(error_kind:string,status=0)=>console.info(JSON.stringify({operation:'services',stage:path.replace(/[0-9a-f-]{36}/g,'{id}'),run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),status,error_kind}));
  const headers:Record<string,string>={Accept:'application/json'};
  if(command&&person){try{headers['X-CSRF-Token']=port.mutationProof();}catch{return {ok:false,words:say.signInAgain};}}
  if(body!==undefined)headers['Content-Type']='application/json';
  const asked=new URLSearchParams(Object.entries(query??{}).flatMap(([key,value])=>value===undefined?[]:[[key,String(value)]])).toString();
  const signal=anySignal([AbortSignal.timeout(file?FILE_MS:command?COMMAND_MS:READ_MS)]);
  let response:Response,read:string;
  try{
   response=await fetch(ROOT+path+(asked&&'?'+asked),{method:command?'POST':'GET',headers,body:file??(body===undefined?undefined:JSON.stringify(body)),
    credentials:person?'same-origin':'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',signal});
   read=response.status===204?'{}':await boundedResponse(response,signal,BYTES);
  }catch{log(signal.aborted?'deadline_exceeded':'unreachable');return {ok:false,words:say.lost};}
  const time=Date.parse(response.headers.get('Date')??'');if(!Number.isNaN(time))offset=time-Date.now();
  let answer:{success?:boolean;data?:unknown;errorCode?:unknown;code?:unknown;message?:unknown}|undefined;
  // The services write null for a field that has nothing in it. For the screens it is not there.
  try{answer=JSON.parse(read,(_,value)=>value===null?undefined:value);}catch{answer=undefined;}
  if(!response.ok){log('refused',response.status);return refused(response.status,answer);}
  const data=answer?.data;
  if(!answer||!good(data)){log('answer_unreadable',response.status);return {ok:false,words:say.unreadable};}
  return {ok:true,value:data as T};
 }
 const get=<T>(path:string,good:check.Check,query?:Ask['query'],person=true)=>send<T>(path,{person,good,query});
 const post=<T>(path:string,body:unknown,good:check.Check,person=true)=>send<T>(path,{person,good,body});
 const act=(booking:Booking,what:string,requestId:string,more={})=>post<Booking>(MARKET+'bookings/'+booking.id+'/'+what,{channel:CHANNEL,requestId,version:booking.version,...more},check.booking);
 const void_=async(asked:Promise<Answer<unknown>>):Promise<Answer<void>>=>{const answer=await asked;return answer.ok?{ok:true,value:undefined}:answer;};
 const tell=(zone:string|undefined,offers:{offeringId?:string;firstStarts?:string[];nextFreeAt?:string}[])=>{for(const o of offers){
  const starts=o.firstStarts??(o.nextFreeAt?[o.nextFreeAt]:[]),last=Date.parse(starts.at(-1)??'');
  // The page of a provider names fewer times than the card of a list. What is newer counts as far as it goes: a time it leaves out was taken.
  if(o.offeringId&&zone)told.set(o.offeringId,{zone,starts:[...starts,...(told.get(o.offeringId)?.starts??[]).filter(at=>Date.parse(at)>last)]});
 }};
 function known(offering:string):Answer<FreeTimes>{
  const {zone,starts}=told.get(offering)??{zone:'UTC',starts:[]};
  if(!starts.length)return {ok:false,words:say.signInForTimes};
  const parts=(at:string,options:Intl.DateTimeFormatOptions)=>new Intl.DateTimeFormat('sv-SE',{timeZone:zone,...options}).format(new Date(at)),days=new Map<string,{at:string;wall:string}[]>();
  for(const at of starts)if(Date.parse(at)>Date.now()+offset){
   const day=parts(at,{year:'numeric',month:'2-digit',day:'2-digit'});days.set(day,[...days.get(day)??[],{at,wall:parts(at,{hour:'2-digit',minute:'2-digit',hourCycle:'h23'})}]);
  }
  return {ok:true,value:{offeringId:offering,timeZone:zone,days:[...days].map(([day,starts])=>({day,starts}))}};
 }
 const place=({line,flat,note,lat,lon}:VisitPlace)=>({line,flat,note,lat,lon});

 const chats:ServiceChats={
  open:(sessionType,referenceId)=>post<ServiceChatSession>('chat/sessions',{sessionType,referenceId},check.chat),
  history:(session,part)=>get<ServiceChatHistory>(CHAT+session+'/history',check.history,{...part,limit:50}),
  send:(session,clientMessageId,content)=>post<ServiceChatMessage>(CHAT+session+'/messages',{clientMessageId,content,messageType:'TEXT'},check.message),
  sendFile:(session,clientMessageId,sent)=>{const file=new FormData();file.append('file',sent);return send<ServiceChatMessage>(CHAT+session+'/files',{person:true,file,query:{clientMessageId},good:check.message});},
  file:(session,file)=>get<ChatFile>(CHAT+session+'/files/'+file,check.chatFile),
  read:(session,upTo)=>void_(post(CHAT+session+'/read',{upTo},check.anything)),
  // Letting somebody write again takes no body here.
  block:(session,block)=>void_(block?post(CHAT+session+'/block',{},check.anything):send(CHAT+session+'/unblock',{person:true,empty:true,good:check.anything})),
  report:(session,reason,words)=>void_(post(CHAT+session+'/reports',{reason,words},check.anything)),
  inbox:before=>get<ChatInbox>('chat/inbox',check.inbox,{before:before?.at,beforeId:before?.id}),
 };
 return {
  now:()=>Date.now()+offset,chats,
  categories:()=>get<ServiceCategory[]>(MARKET+'categories',check.categories,undefined,false),
  async search(search){const answer=await post<SearchPage>(MARKET+'providers/search',search,check.searchPage,false);if(answer.ok)for(const p of answer.value.providers??[])if(p.service)tell(p.timeZone,[p.service]);return answer;},
  async provider(id){const answer=await get<Provider>(MARKET+'providers/'+id,check.provider,undefined,false);if(answer.ok)tell(answer.value.timeZone,answer.value.services??[]);return answer;},
  freeTimes:async(provider,offering,from)=>signedIn()?get<FreeTimes>(MARKET+'providers/'+provider+'/slots',check.freeTimes,{offering,from,days:FREE_DAYS}):from?{ok:false,words:say.signInForTimes}:known(offering),
  hold:({place:where,...request})=>post<Booking>(MARKET+'bookings',{...request,channel:CHANNEL,place:where&&place(where)},check.booking),
  book:(booking,requestId)=>act(booking,'confirm',requestId),
  cancel:(booking,requestId,words)=>act(booking,'cancel',requestId,{words}),
  move:(booking,requestId,startsAt)=>act(booking,'reschedule',requestId,{startsAt}),
  answerSuggestion:(booking,requestId,yes)=>act(booking,'answer-suggestion',requestId,{yes}),
  problem:(booking,requestId,kind,words)=>act(booking,'problem',requestId,{kind,words}),
  object:(booking,requestId,words)=>act(booking,'objection',requestId,{words}),
  booking:id=>get<Booking>(MARKET+'bookings/'+id,check.booking),
  bookings:(past,page)=>get<{bookings:BookingLine[];more:boolean}>(MARKET+'bookings',check.bookings,{past,page}),
  photos:provider=>get<WorkPhoto[]>(MARKET+'providers/'+provider+'/photos',check.photos),
  async ask(providerId){const answer=await post<{id:string}>(MARKET+'enquiries',{providerId,name:LABEL.aCustomer},check.enquiry);return answer.ok?{ok:true,value:answer.value.id}:answer;},
  by:person=>from({getSnapshot:port.getSnapshot,mutationProof:()=>{if(port.getSnapshot().session?.subject!==person)throw new Error('another account');return port.mutationProof();}}),
  wish:(categoryCode,lat,lon)=>void_(post(MARKET+'service-wishes',{categoryCode,lat,lon},check.anything)),
 };
 }
}
