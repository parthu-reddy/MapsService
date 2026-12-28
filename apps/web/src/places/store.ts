import {discardsAccountWork,type PrivateClearReason} from '../session-controller';
import {PlaceFailure,archiveWrite,createWrite,placeInput,replaceWrite,type Place,type PlaceInput,type PlaceKind,type PlaceReceipt,type PlaceWrite} from './api';
import {LABEL} from '../shell/copy';
import {anySignal} from '../signals';

/** The signal is always taken before this wait: a clear during it must also stop what was about to be sent. */
const requests=()=>import('./requests');
/** What the store needs of the session controller. */
export type PlacesPort={
 getSnapshot:()=>{session:{authenticated:boolean;subject?:string}|null};
 mutationProof:()=>string;
 privateRead:<T>(read:(signal:AbortSignal)=>Promise<T>)=>Promise<T>;
};
/** `about` names the point a message belongs to, so one card never shows another's. */
export type Removed={id:string;revision:number;about:string};
export type PlacesState={status:'idle'|'loading'|'ready'|'failed'|'denied';places:readonly Place[];problem:string;
 notice:{text:string;about:string}|null;busy:boolean;retry:boolean;removed:Removed|null;ask:{input:PlaceInput;about:string}|null};
type Command={write:PlaceWrite;about:string;stage:'create'|'replace'|'archive'|'restore';input?:PlaceInput;subject:string};
const EMPTY:PlacesState={status:'idle',places:[],problem:'',notice:null,busy:false,retry:false,removed:null,ask:null};
const DENIED=LABEL.savedPlacesAreNot;
const UNAVAILABLE=LABEL.yourPlacesAreNot;
// A refresh of the session has three seconds for every private panel together.
const REVALIDATE_MS=2000;
export const kindName=(kind:PlaceKind)=>kind==='home'?LABEL.home:kind==='work'?LABEL.work:LABEL.starred;
export const pointKey=(point:[number,number])=>point.map(n=>n.toFixed(6)).join(',');
export const aboutOf=(point:[number,number],ref?:string)=>ref??pointKey(point);
/** The saved place that is this one: the same map feature, or else the same point to 6 decimals. */
export function findSaved(places:readonly Place[],point:[number,number],ref?:string):Place|undefined{
 return (ref?places.find(p=>p.feature_ref===ref):undefined)??places.find(p=>pointKey(p.point)===pointKey(point));
}
function sentence(failure:PlaceFailure,command?:Command):string{
 const slot=command?.input?.kind==='work'?LABEL.work:LABEL.home;
 if(failure.code==='PLACE_KIND_TAKEN')return command?.stage==='restore'?LABEL.youAlreadyHaveA:`You already have a ${slot}. Replace it?`;
 if(failure.code==='PLACE_LIMIT')return LABEL.youHave500Saved;
 if(failure.code==='STALE_REVISION')return LABEL.thisPlaceChangedSomewhere;
 if(failure.status===401)return LABEL.signInAgainTo;
 if(failure.status===429)return LABEL.tooManyRequestsWait;
 // Only the collection says whether the account has access; an ID that is gone answers 404 too.
 if((failure.status===403||failure.status===404)&&(!command||command.stage==='create'))return DENIED;
 return UNAVAILABLE;
}
function log(stage:string,started:number,failure:unknown){
 // Fixed fields only: never a label, a point, a reference or the server's text.
 const status=failure instanceof PlaceFailure?failure.status:-1,code=failure instanceof PlaceFailure?failure.code:'';
 const error_kind=code==='CANCELLED'?'cancelled':code==='INVALID_RESPONSE'?'invalid_response':status===401?'unauthenticated':status===403||status===404?'denied':status===409||status===412?'conflict':status===429?'rate_limited':'unavailable';
 console.info(JSON.stringify({operation:'saved_places',stage,run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind}));
}

/** The one owner of the account's places. Nothing is asked for while signed out, and an answer that arrives after a
 * clear, or for another account, is dropped. */
export class PlacesStore{
 private state=EMPTY;
 private listeners=new Set<()=>void>();
 private epoch=0;
 private reading=0;
 private abort=new AbortController();
 private pending:Command|null=null;
 private readonly port:PlacesPort;
 constructor(port:PlacesPort){this.port=port;}
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener);};};
 getSnapshot=()=>this.state;
 private set(next:Partial<PlacesState>){this.state={...this.state,...next};for(const listener of this.listeners)listener();}
 private subject(){const s=this.port.getSnapshot().session;return s?.authenticated?s.subject??'':null;}
 /** Says whether an answer asked for now may still be shown when it arrives. */
 private ticket(){const epoch=this.epoch,subject=this.subject();return ()=>epoch===this.epoch&&subject===this.subject();}

 clear=(reason:PrivateClearReason)=>{
  this.epoch++;this.abort.abort();this.abort=new AbortController();
  if(discardsAccountWork(reason))this.pending=null;
  this.state=EMPTY;this.set({retry:!!this.pending});
 };
 private shown(places:Place[]){this.set({status:'ready',places,problem:''});}
 private failed(error:unknown,stage:string,started:number){
  log(stage,started,error);
  const failure=error instanceof PlaceFailure?error:new PlaceFailure(0,'UNAVAILABLE');
  this.set({status:failure.status===403||failure.status===404?'denied':'failed',places:[],problem:sentence(failure),ask:null});
 }
 /** Reads the list as a private read. A refusal comes back as a value: a throw would hide every private panel. */
 async load(){
  if(this.subject()===null)return;
  const current=this.ticket(),reading=++this.reading,started=performance.now(),mine=this.abort.signal;
  if(this.state.status!=='ready')this.set({status:'loading'});
  try{
   const answer=await this.port.privateRead(async signal=>{
    try{return {places:await (await requests()).listPlaces(anySignal([signal,mine]))};}
    catch(error){if(signal.aborted)throw error;return {error};}
   });
   if(!current()||reading!==this.reading)return;
   if(answer.places)this.shown(answer.places);else this.failed(answer.error,'list',started);
  }catch(error){if(current()&&reading===this.reading)this.failed(error,'list',started);}
 }
 /** The current-access check: reloads what was or should be shown, empties it on failure, and never throws. */
 validate=async(signal:AbortSignal)=>{
  if(this.subject()===null||this.state.status==='denied'||this.state.status==='loading')return;
  const current=this.ticket(),reading=++this.reading,started=performance.now(),mine=this.abort.signal;
  // A first read begun here is the only one: load() then has nothing left to do.
  if(this.state.status==='idle')this.set({status:'loading'});
  try{
   const places=await (await requests()).listPlaces(anySignal([signal,mine,AbortSignal.timeout(REVALIDATE_MS)]));
   if(current()&&reading===this.reading)this.shown(places);
  }catch(error){if(current()&&reading===this.reading)this.failed(error,'revalidate',started);}
 };

 /** Saves a new place. A second Home or Work is not sent: the visitor is asked first. */
 async save(input:PlaceInput,about:string){
  if(input.kind!=='starred'&&this.state.places.some(p=>p.kind===input.kind)){this.set({ask:{input,about},notice:null});return;}
  await this.send({write:createWrite(input),about,stage:'create',input});
 }
 async confirmReplace(){
  const ask=this.state.ask,old=ask&&this.state.places.find(p=>p.kind===ask.input.kind);
  if(!ask)return;
  this.set({ask:null});
  await this.send(old?{write:replaceWrite(old,ask.input),about:ask.about,stage:'replace',input:ask.input}:{write:createWrite(ask.input),about:ask.about,stage:'create',input:ask.input});
 }
 keep(){this.set({ask:null,notice:null});}
 async rename(place:Place,label:string){
  const input=placeInput(place.kind,label,place.point,place.feature_ref);
  await this.send({write:replaceWrite(place,input),about:aboutOf(place.point,place.feature_ref),stage:'replace',input});
 }
 async remove(place:Place){await this.send({write:archiveWrite(place),about:aboutOf(place.point,place.feature_ref),stage:'archive'});}
 async undo(){
  const removed=this.state.removed;
  if(removed)await this.send({write:archiveWrite(removed,'restore'),about:removed.about,stage:'restore'});
 }
 /** The same key and body again. */
 async again(){const command=this.pending;if(command&&command.subject===this.subject())await this.send(command);}

 private async send(next:Omit<Command,'subject'>|Command){
  const subject=this.subject();
  if(this.state.busy)return;
  let csrf:string;
  try{if(subject===null)throw Error();csrf=this.port.mutationProof();}
  catch{this.set({notice:{text:LABEL.signInAgainTo,about:next.about}});return;}
  const command:Command={...next,subject},current=this.ticket(),started=performance.now(),mine=this.abort.signal;
  this.pending=command;this.set({busy:true,retry:false,notice:null,ask:null});
  try{
   const receipt:PlaceReceipt=await (await requests()).writePlace(command.write,csrf,mine);
   if(!current())return;
   this.pending=null;
   if(command.stage==='archive')this.set({removed:{id:receipt.resource_id,revision:receipt.revision,about:command.about},notice:{text:LABEL.removedFromYourPlaces,about:command.about}});
   else this.set({removed:null});
   await this.load();
  }catch(error){
   if(!current())return;
   log(command.stage,started,error);
   const failure=error instanceof PlaceFailure?error:new PlaceFailure(0,'UNAVAILABLE');
   if(!failure.unknown){this.pending=null;if(command.stage==='restore')this.set({removed:null});}
   this.set({notice:{text:sentence(failure,command),about:command.about},retry:failure.unknown});
   // The list moved under us: read it again, and then ask about the place that holds the slot.
   if(['STALE_REVISION','PLACE_KIND_TAKEN','NOT_FOUND'].includes(failure.code)){
    await this.load();
    if(current()&&failure.code==='PLACE_KIND_TAKEN'&&command.stage==='create'&&command.input)this.set({ask:{input:command.input,about:command.about}});
   }
  }finally{if(current())this.set({busy:false});}
 }
}
