import {postalMessages,type PostalCode,type PostalPoint} from '../map/postal';
import {COPY,LABEL} from '../shell/copy';

export const NO_PIN=LABEL.searchForAPin;
type Office=PostalCode['offices'][number];
export const officeName=(office:Office)=>office.name??office.source_office_id??LABEL.officeNameUnknown;
/** A large PIN has dozens of offices: the first few are listed, the others stay folded away. Order is the source's. */
export const splitOffices=(offices:readonly Office[])=>({first:offices.slice(0,5),rest:offices.slice(5)});
export const neighboursMessage=(state:string)=>state==='COMPLETE_EMPTY'?postalMessages.COMPLETE_EMPTY:LABEL.postalBoundaryAndExact;
/** What a point lookup found. Incomplete or missing coverage is said before anything about the matches. */
export function pointMessage(result:PostalPoint){
 if(result.state==='INCOMPLETE_DATASET')return COPY.postal.incomplete;
 if(result.state==='OUT_OF_COVERAGE')return postalMessages.OUT_OF_COVERAGE;
 if(result.ambiguous)return COPY.postal.several;
 if(result.matches.length===0)return COPY.postal.noneHere;
 return COPY.postal.one;
}
