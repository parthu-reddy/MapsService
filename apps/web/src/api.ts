import type { components } from './api-schema';
export type Capabilities=components['schemas']['Capabilities'];
const featureNames=['map','postal','routing','editing','search','terrain'] as const;
const release=/^[0-9a-f]{64}$/;
const tilejsonURL=/^https?:\/\/[^?#]+\/public\/[0-9a-f]{64}\/basemap\.json$/;
const styleURL=(name:string)=>new RegExp('^https?://[^?#]+/assets/[0-9a-f]{64}/styles/'+name+'\\.json$');
function capability(f:unknown):boolean{
 if(typeof f!=='object'||f===null)return false;
 const c=f as Record<string,unknown>;
 return c.available===true?c.reason==='RELEASE_ACTIVE':c.available===false&&(c.reason==='DATA_RELEASE_UNAVAILABLE'||c.reason==='PUBLIC_MAP_UNBOUND');
}
function mapURLs(m:unknown):boolean{
 if(typeof m!=='object'||m===null)return false;
 const u=m as Record<string,unknown>,styles=u.styles as Record<string,unknown>|null;
 return typeof u.tilejson==='string'&&tilejsonURL.test(u.tilejson)&&typeof styles==='object'&&styles!==null&&['streets','dark'].every(n=>typeof styles[n]==='string'&&styleURL(n).test(styles[n] as string));
}
/** Every feature is named and states why it is or is not available. */
export function isFeatures(value:unknown):value is Capabilities['features'] {
 if(typeof value!=='object'||value===null)return false;
 const features=value as Record<string,unknown>;
 return featureNames.every(name=>capability(features[name]));
}
// The map follows the active release: its URLs are present exactly when the
// release is active and bound to a public map. Nothing else is inferred here.
export function isCapabilities(value:unknown):value is Capabilities {
 if(typeof value!=='object'||value===null)return false;
 const v=value as Record<string,unknown>;
 if(v.api_version!=='v1'||v.country_iso!=='IN'||!(v.release===null||typeof v.release==='string'&&release.test(v.release))||!Number.isSafeInteger(v.release_revision)||(v.release_revision as number)<0||!isFeatures(v.features))return false;
 const features=v.features as Record<string,unknown>;
 const map=(features.map as Record<string,unknown>).available===true;
 if(map!==(v.map!==null)||map&&(v.release===null||!mapURLs(v.map)))return false;
 return featureNames.every(name=>name==='map'||(features[name] as Record<string,unknown>).available===false);
}
export async function capabilities(signal:AbortSignal):Promise<Capabilities> {
 const response=await fetch(import.meta.env.BASE_URL+'api/v1/capabilities',{signal,headers:{Accept:'application/json'},credentials:'same-origin'});
 if(!response.ok)throw new Error('The map service is temporarily unavailable.');
 const data:unknown=await response.json();if(!isCapabilities(data))throw new Error('The map service returned an unexpected response.');return data;
}
