import {discoveryRequest} from '../map/discovery';
import {postalRequest,validPIN,type PostalCode} from '../map/postal';
import type {ReleaseClient} from '../map/release';
import {COPY} from '../shell/copy';

export const pinText=(text:string)=>text.trim().replace(/^pin:/i,'').trim();
/** The answer to typed text. `postal` says the postal service is there. */
export async function textSearch(text:string,params:URLSearchParams,signal:AbortSignal,release:ReleaseClient|undefined,postal:boolean):Promise<any>{
 try{return await discoveryRequest<any>('search',params,signal,release);}
 catch(error){
  // The postal service does not depend on the search index, so a PIN is still found while search is down.
  // That there is no such PIN is an answer, not an outage.
  const code=pinText(text);
  if(signal.aborted||!postal||!validPIN(code)||error instanceof Error&&error.message===COPY.postal.unknown)throw error;
  return {kind:'pin',postal:await postalRequest<PostalCode>(code,new URLSearchParams(),signal,release)};
 }
}
