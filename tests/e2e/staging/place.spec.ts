import {test,expect,type Page} from '@playwright/test';
import {readFile} from 'node:fs/promises';
import {VectorTile} from '@mapbox/vector-tile';
import {PbfReader} from 'pbf';
import {LABEL} from '../../../apps/web/src/shell/copy';
import {openLevel,zoomIn} from '../shell';

// P11-T017 on the deployed site, reading only: one café is the same source object in the category search, in its own
// detail and on the map's tile. Which café is decided outside the page: config/deploy/national-search-corpus.json holds
// rows of the sealed search build. The live page has no source-detail button on a place picked from the map (its map and
// its search are separate releases), so the detail is the one the place card reads for the same id.
const origin=process.env.MAPS_STAGING_ORIGIN!;
if(!/^https:\/\/[a-z0-9.-]+$/.test(origin??''))throw Error('Use python3 scripts/e2e/staging.py');
const config=async(name:string)=>JSON.parse(await readFile(new URL('../../../config/deploy/'+name,import.meta.url),'utf8'));
const CATEGORY='amenity:cafe',DETAIL_ZOOM=14,EXTENT=4096;

type Feature={id:string;osm_type:string;osm_id:string;name:string|null;category:string;geometry:{type:string;coordinates:[number,number]}};
type Answer={release:{source_sha256:string;release_id:string;index_release:string};features:Feature[];exhaustive:boolean};
type Kept={path:string;query:string;set:string|null;body:Answer};
/** Chromium can drop a body the page has consumed, so the page's own search answers are read from a clone. */
async function keepAnswers(page:Page){
 await page.addInitScript(()=>{
  const w=window as typeof window&{__answers?:unknown[]};w.__answers=[];
  const original=window.fetch.bind(window);
  window.fetch=async(...args:Parameters<typeof original>)=>{
   const response=await original(...args),url=new URL(response.url||location.href);
   if(response.ok&&/\/(pois|features\/[^/]+)$/.test(url.pathname)){const copy=response.clone();void copy.json().then(body=>w.__answers!.push({path:decodeURIComponent(url.pathname),query:url.search,set:copy.headers.get('x-maps-release'),body}));}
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

test('a café is one source object in category search, in its detail and on the map',async({page},info)=>{
 const row=(await config('national-search-corpus.json')).pois.find((p:{category:string})=>p.category===CATEGORY),id:string=row.nearest;
 const source:string=(await config('national-services.json')).osm_source_sha256;
 const changing:string[]=[],tiles=new Set<string>();
 page.on('request',r=>{const u=new URL(r.url());if(u.origin===origin&&u.pathname.startsWith('/api/')&&r.method()!=='GET')changing.push(r.method()+' '+u.pathname);});
 page.on('response',r=>{if(r.ok()&&/\/public\/[a-f0-9]{64}\/tiles\/\d+\/\d+\/\d+\.mvt$/.test(new URL(r.url()).pathname))tiles.add(r.url());});
 await keepAnswers(page);
 // The page asks for places in the part of the map that its sheet leaves free. On a phone that part lies above the link's centre and is
 // small, so the link starts lower and one level out: its free part is then around the same point as on a desktop.
 const phone=page.viewportSize()!.width<768;
 await page.goto(`${origin}/?lon=${row.lon}&lat=${phone?(row.lat-.0032).toFixed(4):row.lat}&z=${phone?15:16}`);
 const ready=()=>expect(page.getByRole('status',{name:'Map status',exact:true})).toHaveText('Streets map ready.',{timeout:30000});
 await ready();

 // Category discovery: bounded, never called complete, and only what the source has near this point.
 await openLevel(page,'results');await page.getByRole('button',{name:LABEL.cafes,exact:true}).click();
 const nearby=await answered(page,'/pois');
 expect(new URLSearchParams(nearby.query).get('category')).toBe(CATEGORY);
 expect(nearby.body.exhaustive).toBe(false);expect(nearby.body.features.length).toBeLessThanOrEqual(10);
 for(const f of nearby.body.features){expect(f.category).toBe(CATEGORY);expect(row.expected_ids).toContain(f.id);}
 const listed=nearby.body.features.find(f=>f.id===id)!;expect(listed,'the nearest café of the source is listed').toBeDefined();

 // Its detail, read by the place card.
 await page.getByRole('button',{name:'Select '+id,exact:true}).click();
 const read=await answered(page,'/features/'+id);expect(read.body.features).toHaveLength(1);
 const detail=read.body.features[0];
 for(const key of ['id','osm_type','osm_id','name','category','geometry'] as const)expect(detail[key],key).toEqual(listed[key]);
 expect(detail.id).toBe(`osm:${detail.osm_type}:${detail.osm_id}`);expect(detail.geometry.type).toBe('Point');
 expect(read.body.release).toEqual(nearby.body.release);expect(read.set).toMatch(/^[a-f0-9]{64}$/);expect(read.set).toBe(nearby.set);
 expect(read.body.release.source_sha256).toBe(source);
 const card=page.getByRole('region',{name:LABEL.selectedSearchDetail,exact:true});
 await card.getByText(LABEL.aboutThisData,{exact:true}).click();await expect(card).toContainText(id);

 // The same object on the map: chosen from what is drawn now.
 const [lon,lat]=detail.geometry.coordinates;
 const show=async()=>{await openLevel(page,'home');await page.getByLabel('Longitude',{exact:true}).fill(String(lon));await page.getByLabel('Latitude',{exact:true}).fill(String(lat));await page.getByRole('button',{name:'Show coordinate',exact:true}).click();};
 const zoom=async()=>Number((await page.getByLabel(LABEL.mapView,{exact:true}).innerText()).split('· z')[1].split(' ·')[0]);
 await show();
 for(let i=0;i<8&&await zoom()<19;i++){const before=await zoom();await zoomIn(page);await expect.poll(zoom).toBeGreaterThan(before+.5);}
 await show();await ready();
 const drawn=page.getByLabel(LABEL.visiblePublicFeatures,{exact:true}).getByRole('button',{name:'Inspect '+id,exact:true});
 await expect.poll(async()=>{await page.getByRole('button',{name:LABEL.inThisView,exact:true}).click();return drawn.count();},{timeout:15000}).toBe(1);
 await drawn.click();
 const inspector=page.getByRole('region',{name:LABEL.featureInspector,exact:true});
 await expect(inspector.getByRole('heading',{level:3})).toHaveText(detail.name!);
 await inspector.getByText(LABEL.aboutThisData,{exact:true}).click();
 await expect(inspector.getByText(id,{exact:true}).last()).toBeVisible();await expect(inspector.getByText(detail.osm_type,{exact:true})).toBeVisible();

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
