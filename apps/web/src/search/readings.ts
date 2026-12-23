import {INDIA} from '../map/model';
export type Reading={point:[number,number];query:string;label:string;order:'lonlat'|'latlon'};
const NUMBER='([+\\-\\u2212]?\\d+(?:\\.\\d+)?)';
// The prefix is matched in any case, so that a prefixed coordinate is never mistaken for words and sent as a search.
const PAIR=new RegExp(`^\\s*(?:(lonlat|latlon):\\s*)?${NUMBER}(?:\\s*,\\s*|\\s+)${NUMBER}\\s*$`,'i');
const NAMES={lonlat:'longitude, latitude',latlon:'latitude, longitude'};
const inIndia=([lon,lat]:[number,number])=>lon>=INDIA[0][0]&&lon<=INDIA[1][0]&&lat>=INDIA[0][1]&&lat<=INDIA[1][1];

/** What typed text can mean as a coordinate: nothing, one point, or both orders, latitude first as people paste them. */
export function readings(text:string):Reading[]{
 const match=PAIR.exec(text);if(!match)return [];
 const [a,b]=[match[2],match[3]].map(v=>v.replace('\u2212','-').replace(/^\+/,''));
 const explicit=match[1]?.toLowerCase() as Reading['order']|undefined;
 const orders:Reading['order'][]=explicit?[explicit]:Number(a)===Number(b)?['latlon']:['latlon','lonlat'];
 const all=orders.map((order):Reading=>{
  const [lon,lat]=order==='lonlat'?[a,b]:[b,a];
  return {point:[Number(lon),Number(lat)],query:`lonlat:${lon},${lat}`,label:`${a}, ${b} · ${NAMES[order]}`,order};
 }).filter(({point:[lon,lat]})=>Math.abs(lon)<=180&&Math.abs(lat)<=90);
 // India's longitudes and latitudes do not overlap, so at most one order can lie inside it.
 const local=all.filter(r=>inIndia(r.point));
 return !explicit&&local.length===1?local:all;
}
