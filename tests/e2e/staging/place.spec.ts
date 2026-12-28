import {test,expect,type Page} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {LABEL} from '../../../apps/web/src/shell/copy';
import {openHelp} from '../shell';

// P11-T017 on the deployed site, reading only: one café is the same source object among the places the map shows, in its
// own detail and on the map's tile. Where to look is decided outside the page: the places rows of
// config/deploy/national-search-corpus.json. The page draws the index's places in place of the tile's own icons, so the
// café is chosen from the list of what the map shows, and the tile is checked by its own bytes.
const origin=process.env.MAPS_STAGING_ORIGIN!;
if(!/^https:\/\/[a-z0-9.-]+$/.test(origin??''))throw Error('Use python3 scripts/e2e/staging.py');
const config=async(name:string)=>JSON.parse(await readFile(new URL('../../../config/deploy/'+name,import.meta.url),'utf8'));
const CATEGORY='amenity:cafe',GROUP='food',DETAIL_ZOOM=14,EXTENT=4096;

type Feature={id:string;osm_type:string;osm_id:string;name:string|null;category:string;geometry:{type:string;coordinates:[number,number]}};
type Answer={release:{source_sha256:string;release_id:string;index_release:string};features:Feature[];exhaustive:boolean};
type Kept={path:string;query:string;set:string|null;body:Answer};
type Shown={id:string;label:string;category:string;group:string;point:[number,number]};
type Listing={release:Answer['release'];places:Shown[];total:number};
/** Chromium can drop a body the page has consumed, so the page's own search answers are read from a clone. */
async function keepAnswers(page:Page){
 await page.addInitScript(()=>{
  const w=window as typeof window&{__answers?:unknown[]};w.__answers=[];
  const original=window.fetch.bind(window);
  window.fetch=async(...args:Parameters<typeof original>)=>{
   const response=await original(...args),url=new URL(response.url||location.href);
   if(response.ok&&/\/(places|features\/[^/]+)$/.test(url.pathname)){const copy=response.clone();void copy.json().then(body=>w.__answers!.push({path:decodeURIComponent(url.pathname),query:url.search,set:copy.headers.get('x-maps-release'),body}));}
   return response;
  };
 });
}
const answers=(page:Page)=>page.evaluate(()=>(window as typeof window&{__answers:unknown[]}).__answers) as Promise<Kept[]>;
async function answered(page:Page,ending:string):Promise<Kept>{
 await expect.poll(async()=>(await answers(page)).filter(a=>a.path.endsWith(ending)).length,{timeout:15000}).toBeGreaterThan(0);
 return (await answers(page)).filter(a=>a.path.endsWith(ending)).at(-1)!;
}
/** Where a point lies in the tiles of the deepest zoom: the tile, and the position inside it in tile units. */
function inTile([lon,lat]:[number,number]){
 const n=2**DETAIL_ZOOM,rad=lat*Math.PI/180,x=(lon+180)/360*n,y=(1-Math.asinh(Math.tan(rad))/Math.PI)/2*n;
 return {x:Math.floor(x),y:Math.floor(y),at:[(x%1)*EXTENT,(y%1)*EXTENT]};
}

test('a café is one source object among the places shown, in its detail and on the map',async({page},info)=>{
 const row=(await config('national-search-corpus.json')).places.find((p:{group:string})=>p.group===GROUP);
 const source:string=(await config('national-services.json')).osm_source_sha256;
 const changing:string[]=[],tiles=new Set<string>();
 page.on('request',r=>{const u=new URL(r.url());if(u.origin===origin&&u.pathname.startsWith('/api/')&&r.method()!=='GET')changing.push(r.method()+' '+u.pathname);});
 page.on('response',r=>{if(r.ok()&&/\/public\/[a-f0-9]{64}\/tiles\/\d+\/\d+\/\d+\.mvt$/.test(new URL(r.url()).pathname))tiles.add(r.url());});
 await keepAnswers(page);
 await page.goto(`${origin}/?lon=${row.lon}&lat=${row.lat}&z=16`);
 const ready=()=>expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:30000});
 await ready();

 // Places of one group in this view: bounded, and only of that group inside the box asked for.
 await page.getByRole('button',{name:LABEL.food,exact:true}).click();
 const chosen=async()=>(await answers(page)).filter(a=>a.path.endsWith('/places')&&new URLSearchParams(a.query).get('groups')===GROUP);
 await expect.poll(async()=>(await chosen()).length,{timeout:15000}).toBeGreaterThan(0);
 const nearby=(await chosen()).at(-1)!,listing=nearby.body as unknown as Listing;
 const [west,south,east,north]=new URLSearchParams(nearby.query).get('bbox')!.split(',').map(Number);
 expect(listing.places.length).toBeGreaterThan(0);expect(listing.places.length).toBeLessThanOrEqual(200);expect(listing.total).toBeGreaterThanOrEqual(listing.places.length);
 for(const p of listing.places){expect(p.group).toBe(GROUP);expect(p.point[0]).toBeGreaterThanOrEqual(west);expect(p.point[0]).toBeLessThanOrEqual(east);expect(p.point[1]).toBeGreaterThanOrEqual(south);expect(p.point[1]).toBeLessThanOrEqual(north);}
 // The answer covers a margin around the view, and the page lists only what is on the screen beside the panel.
 const help=await openHelp(page),here=help.getByLabel(LABEL.placesHere,{exact:true}).getByRole('button');
 await expect(here.first()).toBeVisible();const onScreen=await here.evaluateAll(all=>all.map(b=>b.firstChild!.textContent));
 // A café mapped as one point, under a name no other listed place contains, so its button is certain.
 const listed=listing.places.find(p=>p.category===CATEGORY&&p.id.startsWith('osm:node:')&&onScreen.includes(p.label)&&listing.places.filter(o=>o.label.includes(p.label)).length===1)!;
 expect(listed,'a café of the source is listed').toBeDefined();const id=listed.id;

 // Its detail, read by the place card.
 await here.filter({hasText:listed.label}).click();
 const read=await answered(page,'/features/'+id);expect(read.body.features).toHaveLength(1);
 const detail=read.body.features[0];
 expect(detail.id).toBe(id);expect(detail.name).toBe(listed.label);expect(detail.category).toBe(listed.category);
 expect(detail.id).toBe(`osm:${detail.osm_type}:${detail.osm_id}`);expect(detail.geometry.type).toBe('Point');
 for(const axis of [0,1])expect(detail.geometry.coordinates[axis]).toBeCloseTo(listed.point[axis],6);
 expect(read.body.release).toEqual(listing.release);expect(read.set).toMatch(/^[a-f0-9]{64}$/);expect(read.set).toBe(nearby.set);
 expect(read.body.release.source_sha256).toBe(source);
 const card=page.getByRole('region',{name:LABEL.selectedSearchDetail,exact:true});
 await card.getByText(LABEL.aboutThisData,{exact:true}).click();await expect(card).toContainText(id);
 await ready();
 const [lon,lat]=detail.geometry.coordinates;

 // The tile's own bytes, not what the page says about them.
 const place=inTile([lon,lat]),url=[...tiles].find(t=>t.endsWith(`/${DETAIL_ZOOM}/${place.x}/${place.y}.mvt`));
 expect(url,'the map read the tile that holds the café').toBeDefined();
 const response=await page.request.get(url!);expect(response.status()).toBe(200);
 const layer=new VectorTile(new PbfReader(await response.body())).layers.pois;expect(layer.extent).toBe(EXTENT);
 const same=Array.from({length:layer.length},(_,i)=>layer.feature(i)).filter(f=>f.properties.feature_ref===id);
 expect(same).toHaveLength(1);
 expect(same[0].properties).toMatchObject({osm_type:detail.osm_type,osm_id:detail.osm_id,name:detail.name});
 const at=same[0].loadGeometry()[0][0];
 // A tile keeps whole units, about 0.6 m each here.
 expect(Math.abs(at.x-place.at[0])).toBeLessThanOrEqual(1);expect(Math.abs(at.y-place.at[1])).toBeLessThanOrEqual(1);

 expect(changing,'the check only reads').toEqual([]);
 await info.attach('tile-poi-detail-link',{body:JSON.stringify({id,listed,detail,release:read.body.release,release_set:read.set,tile:{path:new URL(url!).pathname,properties:same[0].properties,at:[at.x,at.y],expected:place.at}},null,1),contentType:'application/json'});
});
