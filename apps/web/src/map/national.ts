import {ReleaseClient,publicJSON,publicStartup} from './release';
import {checkRouteCapabilities,directionRequest,type RouteCapabilities} from './directions';
import {checkAttribution,countrySearchOption} from './country';

/** The national release set served beside the static basemap: search, PIN lookup and directions only. */
export type National={client:ReleaseClient;routing:boolean;search:boolean;notices:string[]};

/** Attach the national release when this deployment publishes one. Its absence or failure leaves the static map in
 * place with search, postal and directions unavailable; it never takes down public browsing. */
export async function attachNational(baseURL:string,signal:AbortSignal):Promise<National|null>{
 const base=await publicStartup(baseURL,signal);
 if(!base)return null;
 const started=performance.now();let stage='national_connect';
 try{
  const href=new URL(base,location.href).href,client=new ReleaseClient(href);
  await client.connect(signal);
  stage='national_route_capabilities';
  const routing=checkRouteCapabilities(await directionRequest<RouteCapabilities>('capabilities',signal,undefined,client)).scope==='country_development';
  stage='national_search_options';
  const search=await countrySearchOption(href,signal);
  stage='national_attribution';
  const response=await fetch(new URL('attribution.json',href),{signal:AbortSignal.any([signal,AbortSignal.timeout(5000)]),credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
  if(!response.ok)throw Error('attribution_unavailable');
  const notices=checkAttribution(await publicJSON(response,8192));
  return {client,routing,search,notices};
 }catch{
  if(!signal.aborted)console.info(JSON.stringify({operation:'national_release',stage,cause:'unavailable',elapsed_ms:Math.max(0,Math.round(performance.now()-started))}));
  return null;
 }
}
