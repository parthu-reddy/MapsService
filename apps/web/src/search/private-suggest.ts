import {areaRequest,savedSnapshot,type SavedArea} from '../areas/saved';
import {resourceMatches,type ResourceMatches} from '../map/private-boundaries';
import {LABEL} from '../shell/copy';
import {anySignal} from '../signals';

export const PRIVATE_DEBOUNCE_MS=300,PRIVATE_ROWS=5;
// Inside the controller's three seconds: its deadline would hide every private panel, not only this one.
const ASK_MS=2500;
// A refresh of the session has three seconds for every private panel together.
const REVALIDATE_MS=2000;
/** What the lookup needs of the session controller. */
export type SuggestPort={
 getSnapshot:()=>{session:{authenticated:boolean}|null};
 privateRead:<T>(read:(signal:AbortSignal)=>Promise<T>)=>Promise<T>;
};
export type YourStuffState={items:ResourceMatches['items'];area:SavedArea|null};
const EMPTY:YourStuffState={items:[],area:null};
/** A name to look for: not a PIN, a coordinate or a prefixed form of either, which are never sent. */
export function privateText(text:string):string|null{
 const q=text.trim();
 return [...q].length<2||new TextEncoder().encode(q).length>128||/^(lonlat|latlon|pin):/i.test(q)||/^[\d\s.,;:+\u2212-]+$/.test(q)?null:q;
}
function log(stage:string,started:number){
 // Fixed fields only: never the text, a name, an ID or the server's answer.
 console.info(JSON.stringify({operation:'private_suggest',stage,run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:'access_unavailable'}));
}
async function activeArea(id:string,revision:number,signal:AbortSignal){
 const area=await savedSnapshot(await areaRequest('/'+id,signal));
 if(area.id!==id||area.revision!==revision||area.lifecycle!=='active')throw Error(LABEL.savedAreaChanged);
 return area;
}

/** The account's own saved areas behind the search field: the few that match the typed name, and the one opened from
 * them. Nothing is asked for while signed out; a failure empties this and says nothing. `show` draws or removes the
 * opened area on the map, at once. */
export class YourStuff{
 private state=EMPTY;
 private listeners=new Set<()=>void>();
 private typed=0;
 private opened=0;
 private timer:ReturnType<typeof setTimeout>|undefined;
 private lookup:AbortController|undefined;
 private opening:AbortController|undefined;
 /** The text the rows shown answer. */
 private answered='';
 private readonly port:SuggestPort;
 private readonly show:(area:SavedArea|null)=>void;
 constructor(port:SuggestPort,show:(area:SavedArea|null)=>void){this.port=port;this.show=show;}
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener);};};
 getSnapshot=()=>this.state;
 private set(next:Partial<YourStuffState>){this.state={...this.state,...next};for(const listener of this.listeners)listener();}
 private signedIn(){return !!this.port.getSnapshot().session?.authenticated;}
 /** Forgets the typed name and its rows. The opened area stays. */
 stop=()=>{this.typed++;clearTimeout(this.timer);this.lookup?.abort();this.lookup=undefined;this.answered='';if(this.state.items.length)this.set({items:[]});};
 close=()=>{this.opened++;this.opening?.abort();this.opening=undefined;this.show(null);if(this.state.area)this.set({area:null});};
 clear=()=>{this.stop();this.close();};
 type(text:string){
  this.stop();
  const q=privateText(text);
  if(q===null||!this.signedIn())return;
  const token=this.typed;
  this.timer=setTimeout(()=>void this.ask(token,q),PRIVATE_DEBOUNCE_MS);
 }
 /** A refusal comes back as null: a throw inside a private read would hide every private panel. */
 private read<T>(work:(signal:AbortSignal)=>Promise<T>,own:AbortSignal):Promise<T|null>{
  return this.port.privateRead(async signal=>{
   try{return await work(anySignal([signal,own,AbortSignal.timeout(ASK_MS)]));}catch{return null;}
  }).catch(()=>null);
 }
 private async ask(token:number,q:string){
  if(!this.signedIn())return;
  const own=this.lookup=new AbortController(),started=performance.now();
  const found=await this.read(signal=>resourceMatches(q,undefined,signal),own.signal);
  if(token!==this.typed)return;
  this.lookup=undefined;
  if(!found){log('lookup',started);return;}
  this.answered=q;this.set({items:found.items.slice(0,PRIVATE_ROWS)});
 }
 async open(id:string,revision:number){
  this.clear();
  if(!this.signedIn())return;
  const token=this.opened,own=this.opening=new AbortController(),started=performance.now();
  const area=await this.read(signal=>activeArea(id,revision,signal),own.signal);
  if(token!==this.opened)return;
  this.opening=undefined;
  if(!area){log('open',started);return;}
  this.set({area});this.show(area);
 }
 /** The current-access check of what is shown. It never throws: on failure only this empties. */
 validate=async(signal:AbortSignal)=>{
  const typed=this.typed,opened=this.opened,q=this.answered,area=this.state.area,started=performance.now();
  if(!this.signedIn()||!q&&!area)return;
  const bounded=anySignal([signal,AbortSignal.timeout(REVALIDATE_MS)]);
  try{
   if(q){const found=await resourceMatches(q,undefined,bounded);if(typed===this.typed)this.set({items:found.items.slice(0,PRIVATE_ROWS)});}
   if(area&&opened===this.opened)await activeArea(area.id,area.revision,bounded);
  }catch{
   // A check that the session itself cancelled decides nothing here: whoever cancelled it clears or checks again.
   if(signal.aborted||typed!==this.typed||opened!==this.opened)return;
   this.clear();log('revalidate',started);
  }
 };
}
export function areaText(m2:number):string{
 return m2<1e6?Math.round(m2).toLocaleString('en-IN')+' m²':(m2/1e6).toLocaleString('en-IN',{maximumFractionDigits:2})+' km²';
}
