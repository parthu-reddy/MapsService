import {checkDirections,routeRequest,type DirectionSet,type Mode,type RouteCapabilities,type RouteRequest} from '../map/directions';
import {RequestEpoch} from '../map/model';
import {complete,type StopRow} from './stops';
import {COPY} from '../shell/copy';
import {onlineTimeout} from '../online';

export type RoutePlan={stops:readonly StopRow[];profile:Mode;ferry:boolean;vehicle:string[]};
export type RouteState={phase:'waiting'|'calculating'|'ready'|'failed';message:string;request:RouteRequest|null;result:DirectionSet|null;retryable:boolean};
const SETTLE_MS=250;

export function createCalculator({ask,capabilities,onChange}:{ask:(request:RouteRequest,signal:AbortSignal)=>Promise<DirectionSet>;capabilities:RouteCapabilities;onChange:(s:RouteState)=>void}){
 const epoch=new RequestEpoch(),limit=capabilities.scope==='country_development'?22000:8000;
 // `key` names the request that is pending, in flight or answered; `abandon` is set only while one is in flight.
 let key:string|null=null,phase:RouteState['phase']='waiting',last:RouteState|null=null,stopped=false;
 let wait:ReturnType<typeof setTimeout>|undefined,deadline:(()=>void)|undefined,abandon:(()=>void)|null=null;
 function emit(next:RouteState['phase'],message:string,request:RouteRequest|null=null,result:DirectionSet|null=null,retryable=false){phase=next;last={phase,message,request,result,retryable};onChange(last);}
 function cancel(){key=null;epoch.next();clearTimeout(wait);deadline?.();abandon?.();abandon=null;}
 async function send(request:RouteRequest){
  const controller=new AbortController(),token=epoch.next(),started=performance.now(),requestId=crypto.randomUUID();
  const log=(error_kind:'cancelled'|'directions_rejected'|'deadline_exceeded')=>console.info(JSON.stringify({operation:'routing_workflow',stage:'directions',request_id:requestId,elapsed_ms:Math.round(performance.now()-started),error_kind}));
  abandon=()=>{log('cancelled');controller.abort();};
  deadline=onlineTimeout(()=>{epoch.next();abandon=null;log('deadline_exceeded');controller.abort();emit('failed',COPY.route.timedOut,request,null,true);},limit);
  let result:DirectionSet|null=null,message=COPY.route.unavailable;
  // The wrapper turns a synchronous throw into a rejection, so it is never reported before "calculating".
  try{result=checkDirections(await (async()=>ask(request,controller.signal))(),request);}
  catch(e){if(e instanceof Error)message=e.message;}
  if(!epoch.current(token))return;
  deadline?.();abandon=null;
  if(result)emit('ready','',request,result);else{log('directions_rejected');emit('failed',message,request,null,true);}
 }
 return {
  plan(p:RoutePlan){
   if(stopped)return;
   if(!complete(p.stops)){cancel();emit('waiting','Choose a start and a destination.');return;}
   let request:RouteRequest;
   try{request=routeRequest(p.stops.map(r=>[String(r.endpoint!.point[0]),String(r.endpoint!.point[1])]),p.profile,capabilities,p.ferry,p.vehicle);}
   catch(e){cancel();emit('failed',(e as Error).message);return;}
   const next=JSON.stringify(request);if(next===key)return;
   const atOnce=phase==='waiting';cancel();key=next;
   if(atOnce)void send(request);else wait=setTimeout(()=>void send(request),SETTLE_MS);
   emit('calculating','Finding your route…',request);
  },
  retry(){
   if(stopped||!last?.retryable||!last.request)return;
   const request=last.request;void send(request);emit('calculating','Finding your route…',request);
  },
  stop(){stopped=true;cancel();},
 };
}
