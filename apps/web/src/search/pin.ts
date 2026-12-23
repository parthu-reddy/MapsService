import {postalMessages,type PostalCode,type PostalPoint} from '../map/postal';
import {COPY} from '../shell/copy';

export const NO_PIN='Search for a PIN code to see its boundary and neighbours.';
type Office=PostalCode['offices'][number];
export const officeName=(office:Office)=>office.name??office.source_office_id??'Office name unknown';
/** A large PIN has dozens of offices: the first few are listed, the others stay folded away. Order is the source's. */
export const splitOffices=(offices:readonly Office[])=>({first:offices.slice(0,5),rest:offices.slice(5)});
export const neighboursMessage=(state:string)=>state==='COMPLETE_EMPTY'?postalMessages.COMPLETE_EMPTY:'Postal boundary and exact neighbours loaded.';
/** What a point lookup found. Incomplete or missing coverage is said before anything about the matches. */
export function pointMessage(result:PostalPoint){
 if(result.state==='INCOMPLETE_DATASET')return COPY.postal.incomplete;
 if(result.state==='OUT_OF_COVERAGE')return postalMessages.OUT_OF_COVERAGE;
 if(result.ambiguous)return COPY.postal.several;
 if(result.matches.length===0)return COPY.postal.noneHere;
 return COPY.postal.one;
}
