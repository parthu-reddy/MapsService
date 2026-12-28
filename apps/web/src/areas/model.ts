import {mapsIdentity} from '../auth-lifecycle';
import type {Polygon,MultiPolygon} from 'geojson';
import {boundedResponse} from '../net/read-bounded';
export type AreaInput={name:string;address?:Record<string,string|null>|null;category?:string|null;attributes:Record<string,unknown>;geometry:Polygon|MultiPolygon};
export type Summary={shape_sha256:string;coverage_snapshot:string;source_release:string;coverage_release:string;policy:string;area_m2:number;perimeter_m:number;parts:number;holes:number;vertices:number};
export type Result={document:AreaInput;metadata_json:string;geometry?:Polygon|MultiPolygon;summary?:Summary;input_sha256?:string;preview_sha256?:string;reason?:string};
export const IMPORT_BYTES=10000000;
export const NAME_BYTES=16384;
export function fitsBytes(text:string,limit:number){return text.length<=limit&&new TextEncoder().encode(text).byteLength<=limit;}
export function checkResult(kind:'import'|'validate'|'repair',result:any):Result{
 if(!result?.document || typeof result.document.name!=='string' || !result.document.attributes || !['Polygon','MultiPolygon'].includes(result.document.geometry?.type) || !Array.isArray(result.document.geometry.coordinates))throw Error('Invalid editor response. Draft retained.');
 const fields=JSON.parse(result.metadata_json);if(!fields || typeof fields!=='object'||Array.isArray(fields)||!fields.attributes||Object.keys(fields).some(k=>!['address','category','attributes'].includes(k)))throw Error('Invalid metadata response. Draft retained.');
 if(kind!=='import'){
  const s=result.summary,g=result.geometry;
  if(!s||!g||g.type!==result.document.geometry.type||JSON.stringify(g.coordinates)!==JSON.stringify(result.document.geometry.coordinates)||!/^sha256:[a-f0-9]{64}$/.test(s.shape_sha256)||!/^sha256:[a-f0-9]{64}$/.test(s.coverage_snapshot)||!['area_m2','perimeter_m'].every(k=>typeof s[k]==='number'&&Number.isFinite(s[k])&&s[k]>0)||!['parts','holes','vertices'].every(k=>Number.isSafeInteger(s[k])&&s[k]>=0))throw Error('Invalid canonical validation response. Draft retained.');
 }
 if(kind==='repair'&&(!/^[a-f0-9]{64}$/.test(result.preview_sha256)||!/^[a-f0-9]{64}$/.test(result.input_sha256)||typeof result.reason!=='string'||!result.reason))throw Error('Invalid repair response. Draft retained.');
 return result;
}
export async function editorRequest(kind:'import'|'validate'|'repair',body:string,signal:AbortSignal,csrf?:string):Promise<Result>{
 if(mapsIdentity&&(!csrf||csrf.length!==43))throw Error('Sign in to use the area editor.');
 const headers:Record<string,string>={'Content-Type':'application/json'};
 if(mapsIdentity&&csrf)headers['X-CSRF-Token']=csrf;
 const response=await fetch(new URL(`api/v1/area-editor/${kind}`,new URL(import.meta.env.BASE_URL,location.origin)),{method:'POST',credentials:mapsIdentity?'same-origin':'omit',cache:'no-store',headers,body,signal});
 const text=await boundedResponse(response,signal,IMPORT_BYTES);
 let result;try{result=JSON.parse(text);}catch{throw Error('Area validation is unavailable. Your draft is retained.');}
 if(!response.ok)throw Error([result.code??result.error?.code,result.reason,result.location?.join(', ')].filter(Boolean).join(' · ')||'Area validation is unavailable. Your draft is retained.');
 return checkResult(kind,result);
}
export function metadataJSON(name:string,fields:string){const members=fields.slice(1,-1);return '{"name":'+JSON.stringify(name)+(members?','+members:'')+'}';}
export function documentJSON(name:string,geometry:AreaInput['geometry'],fields:string){return metadataJSON(name,fields).slice(0,-1)+',"geometry":'+JSON.stringify(geometry)+'}';}
export function canonicalExport(document:AreaInput,fields:string){return '{"format":"maps-area-v1","crs":"EPSG:4326","document":'+documentJSON(document.name,document.geometry,fields)+'}';}
