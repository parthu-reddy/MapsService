import type {PlaceInView,PlacesPage} from './discovery';

/** West, south, east, north, in degrees. */
export type Box=[number,number,number,number];
export type Looking={box:Box;zoom:number;groups:readonly string[]};
/** `problem`: the view is too wide to list, or the service did not answer. `places` may be more than the view holds. */
export type InView={places:readonly PlaceInView[];groups:readonly string[];problem:''|'zoom'|'failed';
 /** An answer for this very choice of groups has arrived. */
 known:boolean;
 /** The answer left places out, so there are more than are listed. */
 more:boolean};
export const PLACES_FROM=15,WAIT_MS=250,MOST=200,WIDEST=.25,STEP=.01;

/** Without a choice the map shows its own places until the streets are close enough for ours. */
export const placesWanted=(zoom:number,groups:readonly string[])=>groups.length>0||zoom>=PLACES_FROM;
/** The box that is asked for: the view, widened to whole hundredths of a degree (about a kilometre), so that the request
 * does not say exactly where the visitor looks and a small move needs none. Null where the view is too wide to list. */
export function askedBox([west,south,east,north]:Box):Box|null{
 const down=(v:number)=>Math.floor(v/STEP+1e-9),up=(v:number)=>Math.ceil(v/STEP-1e-9);
 const cells=[down(west),down(south),up(east),up(north)],most=Math.round(WIDEST/STEP);
 if(cells[2]-cells[0]>most||cells[3]-cells[1]>most||!cells.every(Number.isFinite))return null;
 return cells.map(v=>Number((v*STEP).toFixed(2))) as Box;
}
const inside=([west,south,east,north]:Box,[lon,lat]:[number,number])=>lon>=west&&lon<=east&&lat>=south&&lat<=north;
export const holds=(outer:Box,inner:Box)=>outer[0]<=inner[0]&&outer[1]<=inner[1]&&outer[2]>=inner[2]&&outer[3]>=inner[3];
export const placesIn=<P extends {point:[number,number]}>(places:readonly P[],box:Box)=>places.filter(place=>inside(box,place.point));
/** Without the places that our own layer draws. */
export const unlinked=(state:InView,linked?:ReadonlySet<string>):InView=>linked?.size?{...state,places:state.places.filter(place=>!linked.has(place.id))}:state;
const same=(a:readonly string[],b:readonly string[])=>a.length===b.length&&a.every(name=>b.includes(name));
const NOTHING:InView={places:[],groups:[],problem:'',known:false,more:false};

/** Keeps the places of the view. It asks once the map rests, and at once for a new choice of groups; a late answer for an
 * older view changes nothing; and what is shown stays until the next answer, so the map never flickers. */
export function createPlaces({ask,onChange}:{ask:(params:URLSearchParams,signal:AbortSignal)=>Promise<PlacesPage>;onChange:(state:InView)=>void}){
 let state=NOTHING,latest=0,timer:ReturnType<typeof setTimeout>|undefined,flight:AbortController|undefined,answered:{box:Box;groups:readonly string[];more:boolean}|null=null,chosen:readonly string[]=[];
 const report=(next:InView)=>{state=next;onChange(next);};
 function stop(){latest++;clearTimeout(timer);flight?.abort();flight=undefined;}
 async function send(token:number,box:Box,groups:readonly string[]){
  const {signal}=flight=new AbortController();
  try{
   const page=await ask(new URLSearchParams({bbox:box.join(','),...(groups.length?{groups:groups.join(',')}:{}),limit:String(MOST),lang:'en'}),signal);
   if(token!==latest)return;
   const more=page.total>page.places.length;
   answered={box,groups,more};report({places:page.places,groups,problem:'',known:true,more});
  }catch{if(token===latest){answered=null;report({...state,problem:'failed'});}}
 }
 return {
  look({box,zoom,groups}:Looking){
   stop();
   const token=latest,changed=!same(groups,chosen);chosen=[...groups];
   if(!placesWanted(zoom,groups)){answered=null;if(state!==NOTHING)report(NOTHING);return;}
   const wanted=askedBox(box);
   if(!wanted){answered=null;report({...NOTHING,groups:chosen,problem:'zoom'});return;}
   // A whole answer also answers every view inside it; one that was cut, only its own.
   if(answered&&same(answered.groups,groups)&&(answered.more?answered.box.join()===wanted.join():holds(answered.box,wanted))){if(state.problem)report({...state,problem:''});return;}
   // What the new choice leaves out goes at once, before the answer.
   if(changed)report({places:groups.length?state.places.filter(place=>groups.includes(place.group)):state.places,groups:chosen,problem:'',known:false,more:false});
   timer=setTimeout(()=>void send(token,wanted,chosen),changed?0:WAIT_MS);
  },
  /** Asks again for the same view, after a failure. */
  retry(looking:Looking){answered=null;this.look(looking);},
  stop,
 };
}
export type PlaceFeature={type:'Feature';geometry:{type:'Point';coordinates:[number,number]};properties:{id:string;name:string;group:string;order:number}};
/** The places as the map draws them, best first. The chosen one is drawn by its card instead, so no place is there twice. */
export const placeFeatures=(places:readonly PlaceInView[],chosen:string|null):PlaceFeature[]=>places.flatMap((place,order)=>place.id===chosen?[]:[{type:'Feature' as const,geometry:{type:'Point' as const,coordinates:place.point},properties:{id:place.id,name:place.label,group:place.group,order}}]);
