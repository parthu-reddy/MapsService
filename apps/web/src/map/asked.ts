// What the server answers to typed text besides places: suggestions, one PIN code and one coordinate. Only the search field
// needs these checks, so they are not part of the page's first load.
import {checkRelease,checkSearchPage,groupName,invalid,lonLat,SOURCE_CATEGORY_LIMIT,uuid,type Endpoint,type SearchRelease,type SuggestPage} from './discovery';
import {coordinate,publicPlaceID} from './model';
import {COPY} from '../shell/copy';

const decimal=/^-?\d+(\.\d+)?$/;
function suggestionID(kind:string,id:string){
 if(kind==='place')return publicPlaceID(id);
 if(kind==='pin_code')return /^pin:\d{6}$/.test(id);
 if(kind!=='coordinate'||!id.startsWith('lonlat:'))return false;
 const parts=id.slice(7).split(',');
 return parts.length===2&&parts.every(v=>decimal.test(v))&&lonLat(Number(parts[0]),Number(parts[1]));
}
export function checkSuggestPage(p:SuggestPage,prior?:SearchRelease):SuggestPage{try{
 checkRelease(p.release,prior);
 if(p.exhaustive!==false||!Array.isArray(p.suggestions)||p.suggestions.length>10)throw invalid();
 const seen=new Set<string>();
 for(const s of p.suggestions){
  if(!s||typeof s.id!=='string'||!suggestionID(s.kind,s.id)||seen.has(s.id)||typeof s.label!=='string'||!s.label||s.label.length>4096||typeof s.secondary!=='string'||s.secondary.length>4096||typeof s.category!=='string'||s.category.length>SOURCE_CATEGORY_LIMIT||!Array.isArray(s.point)||s.point.length!==2||!lonLat(s.point[0],s.point[1])||!groupName(s.group)||s.match!=='exact'&&s.match!=='near')throw invalid();
  seen.add(s.id);
 }return p;
}catch{throw invalid();}}
export function checkCountryPostcodeObservation(v:any,code:string,enabled:boolean):string{
 if(!enabled||!/^\d{6}$/.test(code)||v?.kind!=='postcode_observation'||v.country_iso!=='IN'||v.postal_code!==code||v.observation_status!=='observed'||v.official_directory!==false||v.boundary_available!==false||v.coverage_complete!==false)throw invalid();
 checkSearchPage({release:v.release,features:[],next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}});
 return code;
}
export function coordinateEndpoint(raw:string,v:any,allowCountry=false):Endpoint{
 const text=raw.trim(),order=text.startsWith('lonlat:')?'lonlat':text.startsWith('latlon:')?'latlon':null;
 const parts=text.slice(7).split(',');if(!order||parts.length!==2)throw invalid();
 const expected=coordinate(...(order==='lonlat'?parts:parts.reverse()) as [string,string]);
 if(v?.kind!=='coordinate'||v.location?.lon!==expected[0]||v.location?.lat!==expected[1]||!v.postal||!Array.isArray(v.postal.matches)||v.postal.release?.country_iso!=='IN'||!uuid(v.postal.release?.release_id)||!uuid(v.postal.release?.coverage_release_id))throw invalid();
 if(allowCountry&&v.coordinate_scope==='country_development'){
  if(expected[0]<67||expected[0]>99||expected[1]<5||expected[1]>38)throw invalid();
  const page=checkSearchPage({release:v.coordinate_release,features:[],next_cursor:null,exhaustive:false,interpretation:{confidence:'unassessed',address_verified:false,ambiguity:'not_resolved',coverage_rule:'full_canonical_geometry'}});
  return {label:'Chosen coordinate; postal coverage may be unavailable',id:'coordinate',release:'Search '+page.release.release_id+' / '+page.release.index_release,point:expected};
 }
 if(v.postal.supported_coverage!==true)throw Error(COPY.search.coordinateOutside);
 return {label:'Chosen coordinate',id:'coordinate',release:'Postal '+v.postal.release.release_id+' / coverage '+v.postal.release.coverage_release_id,point:expected};
}
export function searchText(s:string){if(!s.trim()||new TextEncoder().encode(s).length>128||/[\u0000-\u001f\u007f]/.test(s))throw Error(COPY.search.tooLong);return s;}
