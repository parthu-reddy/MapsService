import {publicJSON} from './release';
export type CountryMap={assetRelease:string;archive:string;omissions:number;bounds:[[number,number],[number,number]]};
const digest=/^[a-f0-9]{64}$/;
async function read(url:string,signal:AbortSignal,limit:number){
 const response=await fetch(url,{signal:AbortSignal.any([signal,AbortSignal.timeout(10000)]),credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
 if(!response.ok)throw Error('India basemap is unavailable. Retry map.');
 return publicJSON(response,limit);
}
export async function countryOption(base:string,signal:AbortSignal):Promise<string|undefined>{
 const url=new URL('map-options.json',base);
 const response=await fetch(url,{signal:AbortSignal.any([signal,AbortSignal.timeout(5000)]),credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
 if(response.status===404)return undefined;
 if(!response.ok)throw Error('Map coverage configuration is unavailable. Retry the connection.');
 const value=await publicJSON(response,2048),expected=new URL('/preview.json',url);
 if(value.version===1&&value.country_url===null)return undefined;
 if(value.version!==1||value.country_url!==expected.href||expected.protocol!=='http:'||expected.hostname!=='127.0.0.1')throw Error('Invalid local map coverage configuration.');
 return expected.href;
}
export async function countrySearchOption(base:string,signal:AbortSignal):Promise<boolean>{
 const response=await fetch(new URL('search-options.json',base),{signal:AbortSignal.any([signal,AbortSignal.timeout(5000)]),credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'});
 if(response.status===404)return false;
 if(!response.ok)throw Error('Search coverage configuration is unavailable. Retry the connection.');
 const value=await publicJSON(response,2048);
 if(value.version!==1||value.production_admitted!==false||!['regional_development','country_development'].includes(value.scope)||!['regional_development','selected_original_source_development'].includes(value.postal_boundaries))throw Error('Invalid local search coverage configuration.');
 return value.scope==='country_development';
}
export async function countryMap(url:string,signal:AbortSignal):Promise<CountryMap>{
 const expected=new URL('/preview.json',location.href);
 if(url!==expected.href||expected.protocol!=='http:'||expected.hostname!=='127.0.0.1')throw Error('Invalid local India map.');
 const info=await read(url,signal,4096);
 if(info.scope!=='local_country_basemap_preview'||info.production_ready!==false||!digest.test(info.archive_sha256)||!digest.test(info.source_sha256)||!Number.isInteger(info.rejected_display_geometries)||info.rejected_display_geometries<0||info.rejected_display_geometries>100000)throw Error('Invalid India basemap release.');
 const assets=new URL(info.asset_release);
 if(assets.origin!==expected.origin||assets.username||assets.password||assets.search||assets.hash||!/^\/assets\/[a-f0-9]{64}\/release.json$/.test(assets.pathname))throw Error('Invalid India map assets.');
 return {assetRelease:assets.href,archive:info.archive_sha256,omissions:info.rejected_display_geometries,bounds:[[67,5],[99,38]]};
}
/** Data notices for the attached set's services, from its own attribution document. */
export function checkAttribution(value:unknown):string[]{
 const v=value as {version?:unknown;notices?:unknown};
 if(typeof v!=='object'||v===null||v.version!==1||!Array.isArray(v.notices)||v.notices.length<1||v.notices.length>8)throw Error('Invalid data notices.');
 return v.notices.map(n=>{const text=(n as {text?:unknown})?.text;if(typeof text!=='string'||text.length<16||text.length>1024||/[\r\n]/.test(text))throw Error('Invalid data notices.');return text;});
}
