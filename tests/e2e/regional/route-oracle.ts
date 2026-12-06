import {expect,type Page} from '@playwright/test';
/** Different dated OSM extracts need not choose the same Bengaluru path.
 * Independently check geodesic path length instead of copying a new native total
 * into the older regional golden. Exact four-city source-way oracles stay separate.
 */
export async function bengaluruSummary(page:Page,audit:any[],settle:()=>Promise<void>){
 if(process.env.MAPS_COUNTRY_ROUTING!=='1'){await expect(page.getByLabel('Selected route summary')).toContainText('1.29 km');return;}
 await expect(page.getByRole('status',{name:'Directions status',exact:true})).toContainText('Directions ready.');await settle();
 const row=audit.filter(r=>r.url.endsWith('/graph/directions')&&r.status===200).at(-1);expect(row).toBeDefined();const route=JSON.parse(row.body).routes[0];
 expect(route.graph_release).toBe('sha256:b6c7b69855d3c40aae1926734fc55bce30c1b3f5685909e3bb1482beeecfc653');
 let metres=0;
 for(const leg of route.legs){for(let i=1;i<leg.coordinates.length;i++){const a=leg.coordinates[i-1],b=leg.coordinates[i],rad=Math.PI/180;const q=Math.sin((b[1]-a[1])*rad/2)**2+Math.cos(a[1]*rad)*Math.cos(b[1]*rad)*Math.sin((b[0]-a[0])*rad/2)**2;metres+=12742008.8*Math.asin(Math.sqrt(Math.min(1,q)));}}
 expect(metres).toBeGreaterThan(1000);expect(metres).toBeLessThan(2500);expect(Math.abs(route.distance_m-metres)).toBeLessThan(Math.max(3,metres*.03));
 await expect(page.getByLabel('Selected route summary')).toContainText((route.distance_m/1000).toFixed(2)+' km');
}
