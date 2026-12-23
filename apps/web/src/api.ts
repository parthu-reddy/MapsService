import type { components } from './api-schema';
type Features=components['schemas']['Capabilities']['features'];
const featureNames=['map','postal','routing','editing','search','terrain'] as const;
export function isCapability(f:unknown):f is Features['map']{
 if(typeof f!=='object'||f===null)return false;
 const c=f as Record<string,unknown>;
 return c.available===true?c.reason==='RELEASE_ACTIVE':c.available===false&&(c.reason==='DATA_RELEASE_UNAVAILABLE'||c.reason==='PUBLIC_MAP_UNBOUND');
}
/** Every feature is named and states why it is or is not available. */
export function isFeatures(value:unknown):value is Features {
 if(typeof value!=='object'||value===null)return false;
 const features=value as Record<string,unknown>;
 return featureNames.every(name=>isCapability(features[name]));
}
