/** The mean radius in metres, the same one the services measure with (internal/platform/geodesy). */
export const EARTH_RADIUS_M=6371008.8;
/** The distance between two places, each longitude first. */
export function metres([lon1,lat1]:readonly [number,number],[lon2,lat2]:readonly [number,number]):number{
 const rad=Math.PI/180,half=(d:number)=>Math.sin(d*rad/2)**2;
 return 2*EARTH_RADIUS_M*Math.asin(Math.min(1,Math.sqrt(half(lat2-lat1)+Math.cos(lat1*rad)*Math.cos(lat2*rad)*half(lon2-lon1))));
}
