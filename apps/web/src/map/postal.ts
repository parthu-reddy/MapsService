import {publicJSON,ReleaseError,type ReleaseClient} from './release';
import type {Feature,MultiPolygon,Polygon} from 'geojson';
import type {components} from '../api-schema';
import {COPY} from '../shell/copy';
import {sendOnline} from '../online';
export type PostalCode=components['schemas']['PostalCode'];
export type PostalPoint=components['schemas']['PostalPoint'];
export type PostalFeature=Feature<Polygon|MultiPolygon,{country_iso:string;postal_code:string;boundary_release_id:string;relation?:string;shared_border_m?:number}>;
export type PostalPage={type:'FeatureCollection';target:PostalCode;state:string;complete:boolean;adjacency_release_id:string;algorithm_version:string;total_count:number;returned_count:number;next_cursor:string|null;features:PostalFeature[]};
export const PAGE_SIZE=16;
export const validPIN=(code:string)=>/^[0-9]{6}$/.test(code);
const uuid=(value:string)=>/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(value);
export function checkCode(c:PostalCode,code:string){
 if(!c||c.country_iso!=='IN'||c.postal_code!==code||!validPIN(code)||!c.release||!uuid(c.release.release_id)||c.release.country_iso!=='IN'||!uuid(c.release.boundary_release_id)||!Array.isArray(c.release.sources)||!Array.isArray(c.offices)||typeof c.geometry_available!=='boolean'||typeof c.dataset_complete!=='boolean'||!['AVAILABLE','GEOMETRY_UNAVAILABLE','INCOMPLETE_DATASET'].includes(c.state))throw Error('Postal response identity is inconsistent. Retry the search.');
 return c;
}
export function checkPostalPoint(value:PostalPoint):PostalPoint {
 const release=value?.release;
 if(!release||release.country_iso!=='IN'||!uuid(release.release_id)||!uuid(release.boundary_release_id)||!Array.isArray(release.sources)||
  typeof value.supported_coverage!=='boolean'||typeof value.dataset_complete!=='boolean'||typeof value.ambiguous!=='boolean'||
  !Array.isArray(value.matches)||value.matches.length>128||value.matches.some(match=>!match||match.country_iso!=='IN'||!validPIN(match.postal_code)||typeof match.on_boundary!=='boolean')){
  throw Error('Invalid postal point result.');
 }
 const count=value.matches.length;
 if(new Set(value.matches.map(match=>match.postal_code)).size!==count||value.ambiguous!==(count>1)||
  !value.supported_coverage&&(count>0||value.dataset_complete))throw Error('Inconsistent postal point result.');
 let expected:PostalPoint['state'];
 if(!value.supported_coverage)expected='OUT_OF_COVERAGE';
 else if(!value.dataset_complete)expected='INCOMPLETE_DATASET';
 else if(count===0)expected='COMPLETE_EMPTY';
 else expected=count===1?'MATCH':'AMBIGUOUS_MATCH';
 if(value.state!==expected)throw Error('Inconsistent postal point result.');
 return value;
}
export function checkGeometry(f:PostalFeature,code:string,boundary:string){
 if(!f||f.type!=='Feature'||f.id!=='IN:'+code||f.properties?.country_iso!=='IN'||f.properties?.postal_code!==code||f.properties?.boundary_release_id!==boundary||!f.geometry||!['Polygon','MultiPolygon'].includes(f.geometry.type))throw Error('Postal geometry does not match the selected release. Retry the search.');
 let vertices=0;
 const walk=(v:unknown):void=>{if(!Array.isArray(v)||v.length===0)throw Error('Invalid postal geometry.');if(typeof v[0]==='number'){if(v.length!==2||!v.every(Number.isFinite)||Math.abs(v[0])>180||Math.abs(v[1])>90||++vertices>20000)throw Error('Postal geometry exceeds the display budget.');}else v.forEach(walk);};walk(f.geometry.coordinates);
 return f;
}
export function checkPage(p:PostalPage,target:PostalCode,prior?:PostalPage){
 checkCode(p.target,target.postal_code);
 if(p.type!=='FeatureCollection'||JSON.stringify(p.target.release)!==JSON.stringify(target.release)||!p.complete||!['COMPLETE','COMPLETE_EMPTY'].includes(p.state)||!uuid(p.adjacency_release_id)||!p.algorithm_version||!Number.isInteger(p.total_count)||p.total_count<0||p.total_count>128||!Array.isArray(p.features)||p.features.length>PAGE_SIZE||p.returned_count!==p.features.length||p.returned_count>p.total_count||p.next_cursor!==null&&(typeof p.next_cursor!=='string'||!p.next_cursor||p.next_cursor.length>1024))throw Error('Postal neighbours changed or returned an invalid page. Retry the search.');
 if(prior&&(p.adjacency_release_id!==prior.adjacency_release_id||p.algorithm_version!==prior.algorithm_version||p.total_count!==prior.total_count))throw Error(COPY.postal.released);
 if(p.state==='COMPLETE_EMPTY'&&p.total_count!==0||p.next_cursor&&p.returned_count===0||!prior&&!p.next_cursor&&p.returned_count!==p.total_count)throw Error('Postal page counts are inconsistent. Retry the search.');
 const seen=new Set<string>();
 for(const f of p.features){const c=f.properties.postal_code;checkGeometry(f,c,target.release.boundary_release_id);const {relation,shared_border_m:len}=f.properties;if(!validPIN(c)||c===target.postal_code||seen.has(c)||!['EDGE_NEIGHBOUR','POINT_CONTACT'].includes(relation??'')||typeof len!=='number'||!Number.isFinite(len)||(relation==='EDGE_NEIGHBOUR'?len<=0:len!==0))throw Error('Postal neighbour identity is inconsistent.');seen.add(c);}
 return p;
}
export function borderLength(m:number){return m>0&&m<.01?'<0.01 m':m.toFixed(2)+' m';}
export function bounds(features:PostalFeature[]):[[number,number],[number,number]]{
 let west=180,south=90,east=-180,north=-90;
 const walk=(v:unknown):void=>{const a=v as unknown[];if(typeof a[0]==='number'){const [x,y]=a as number[];west=Math.min(west,x);east=Math.max(east,x);south=Math.min(south,y);north=Math.max(north,y);}else a.forEach(walk);};features.forEach(f=>walk(f.geometry.coordinates));return [[west,south],[east,north]];
}
export const postalMessages:Record<string,string>={UNKNOWN_POSTAL_CODE:COPY.postal.unknown,GEOMETRY_UNAVAILABLE:COPY.postal.noBoundary,INCOMPLETE_DATASET:COPY.postal.maybeMore,COMPLETE_EMPTY:'No exact neighbours in this complete postal release.',OUT_OF_COVERAGE:'This point is outside supported postal coverage.',DATA_RELEASE_UNAVAILABLE:COPY.postal.notYet,POSTAL_UNAVAILABLE:COPY.postal.temporarily,ADJACENCY_UNAVAILABLE:'The neighbour graph is unavailable. Retry the search.',RELEASE_MISMATCH:COPY.postal.released,TOO_COMPLEX:COPY.postal.tooComplex};
export async function postalRequest<T>(path:string,params:URLSearchParams,signal:AbortSignal,release?:ReleaseClient):Promise<T>{
 const suffix=path+(params.size?'?'+params:'');
 let response:Response,value:any;
 try{
  response=release?await release.fetch('postal',suffix,signal):await sendOnline(()=>fetch(import.meta.env.BASE_URL+'api/v1/countries/IN/postal-codes/'+suffix,{signal,credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer',headers:{Accept:'application/geo+json, application/json'}}),signal);
  value=await publicJSON(response,1048576);
 }catch(error){
  // A release error carries only its code, which is for the log, not for a visitor.
  if(signal.aborted)throw error;
  throw Error(error instanceof ReleaseError&&['RELEASE_RELOAD_REQUIRED','RELEASE_CONTEXT_MISMATCH'].includes(error.code)?COPY.postal.released:COPY.postal.temporarily);
 }
 if(!response.ok)throw Error(postalMessages[value?.error?.code]??COPY.postal.unavailable);
 return value as T;
}
