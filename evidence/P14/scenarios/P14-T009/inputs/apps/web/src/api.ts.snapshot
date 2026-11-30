import type { components } from './api-schema';
export type Capabilities=components['schemas']['Capabilities'];
const featureNames=['map','postal','routing','editing','search','terrain'] as const;
export function isCapabilities(value:unknown):value is Capabilities {
 if(typeof value!=='object'||value===null)return false;
 const v=value as Record<string,unknown>;
 if(v.api_version!=='v1'||v.country_iso!=='IN'||v.release!==null||typeof v.features!=='object'||v.features===null)return false;
 const features=v.features as Record<string,unknown>;
 return featureNames.every(name=>{const f=features[name];return typeof f==='object'&&f!==null&&(f as Record<string,unknown>).available===false&&(f as Record<string,unknown>).reason==='DATA_RELEASE_UNAVAILABLE';});
}
export async function capabilities(signal:AbortSignal):Promise<Capabilities> {
 const response=await fetch(import.meta.env.BASE_URL+'api/v1/capabilities',{signal,headers:{Accept:'application/json'},credentials:'same-origin'});
 if(!response.ok)throw new Error('The map service is temporarily unavailable.');
 const data:unknown=await response.json();if(!isCapabilities(data))throw new Error('The map service returned an unexpected response.');return data;
}
