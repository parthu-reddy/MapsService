// The browser's check of a POST /api/v1/spatial/relations page over saved areas. RelationsPanel uses it, and the load
// users' live smoke (scripts/performance/web_private_check.mjs) runs the same function on live answers (CP-095).
export type Pair={id:string;relation:string;shared_border_m:number;distance_m:number|null;de9im:string;within_3m_diagnostic:boolean};
export type Analysis={crs:'EPSG:4326';algorithm_version:string;analysis_sha256:string;total_count:number;returned_count:number;next_cursor:string|null;results:Pair[]};
const relations=new Set(['IDENTICAL','CONTAINS','WITHIN','OVERLAP','EDGE_NEIGHBOUR','POINT_CONTACT','DISJOINT']);
// candidates: the ids of the compared areas; previous: the page this one continues, if any. Throws on any mismatch.
export function checkAnalysis(value:any,candidates:string[],previous:Analysis|null):Analysis{
 if(value?.crs!=='EPSG:4326'||value.algorithm_version!=='postal-exact-wgs84-v1'||!/^[a-f0-9]{64}$/.test(value.analysis_sha256)||value.total_count!==candidates.length||!Array.isArray(value.results)||value.results.length!==value.returned_count||value.results.length>16||value.results.some((row:any)=>!candidates.includes(row.id)||!relations.has(row.relation)||!Number.isFinite(row.shared_border_m)||row.shared_border_m<0||row.distance_m!==null&&(!Number.isFinite(row.distance_m)||row.distance_m<0)||!/^[012FT*]{9}$/.test(row.de9im)||typeof row.within_3m_diagnostic!=='boolean')||value.next_cursor!==null&&(typeof value.next_cursor!=='string'||value.next_cursor.length>2048)||previous&&previous.analysis_sha256!==value.analysis_sha256)throw Error('Invalid analysis response.');
 return value as Analysis;
}
