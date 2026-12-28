import {ReleaseClient,ReleaseError,publicJSON} from './release';
import {checkRouteCapabilities,type RouteCapabilities} from './directions';
import {checkAttribution,checkSearchOptions} from './country';
import {isCapability,isFeatures} from '../api';
import {stageLine,type AssetRelease} from '../map-assets/load';
import {anySignal} from '../signals';

/** Everything the browser needs to construct the map, from the release's one startup document. */
export type Startup={base:string;client:ReleaseClient;routes:RouteCapabilities;routing:boolean;search:boolean;notices:string[];assets:AssetRelease|null;searchAvailable:boolean;suggest:boolean};

/** The release published under this deployment's own public host, or null. A null never takes down public browsing:
 * the static map stays in place with search, PIN lookup and directions unavailable. */
export function startup(baseURL:string,signal:AbortSignal):Promise<Startup|null>{
 return releaseStartup(baseURL+'api/v1/release/',signal);
}
/** The same, for a release API at a known base. The document must name that base: a response never chooses another. */
export async function releaseStartup(base:string,signal:AbortSignal):Promise<Startup|null>{
 const started=performance.now();let stage='transport',response:Response|undefined;
 const run=crypto.randomUUID();
 const line=(errorKind:string|null,detail:Record<string,unknown>={})=>stageLine('startup',run,started,errorKind,{...detail,request_id:response?.headers.get('X-Request-ID')?.match(/^[a-zA-Z0-9-]{1,80}$/)?.[0]??null});
 const log=(errorKind:string):null=>{line(errorKind,{step:stage});return null;};
 try{
  // no-cache: the browser keeps the document and revalidates it with its ETag.
  response=await fetch(base+'bootstrap',{signal:anySignal([signal,AbortSignal.timeout(5000)]),credentials:'omit',redirect:'error',cache:'no-cache',referrerPolicy:'no-referrer'});
  if(!response.ok)return response.status===404?null:log('unavailable');
  stage='decode';
  if(!response.headers.get('content-type')?.startsWith('application/json'))return log('invalid');
  const value=await publicJSON(response,16384);
  signal.throwIfAborted();
  stage='document';
  const href=new URL(base,location.href);
  if(typeof value!=='object'||value===null||value.version!==1||value.base!==href.pathname)return log('invalid');
  stage='context_identity';
  const client=new ReleaseClient(href.href);
  client.adopt(value.context);
  stage='route_capabilities';
  const routes=checkRouteCapabilities(value.route_capabilities);
  stage='search_options';
  const search=value.search_options===null?false:checkSearchOptions(value.search_options);
  stage='attribution';
  const notices=value.attribution===null?[]:checkAttribution(value.attribution);
  stage='assets';
  // Only the shape of the section; the workspace checks it against the URL it is published at.
  if(typeof value.assets!=='object'||Array.isArray(value.assets))return log('invalid');
  stage='features';
  if(!isFeatures(value.features))return log('invalid');
  stage='suggest';
  if(!isCapability(value.suggest))return log('invalid');
  line(null);
  return {base,client,routes,routing:routes.scope==='country_development',search,notices,assets:value.assets,searchAvailable:value.features.search.available,suggest:value.suggest.available};
 }catch(error){
  if(signal.aborted)return log('request_cancelled');
  if(stage==='context_identity'&&error instanceof ReleaseError)return log(error.code);
  return log(stage==='transport'?'unavailable':'invalid');
 }
}
