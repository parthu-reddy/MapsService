import {test as base,expect} from '@playwright/test';
import fs from 'node:fs/promises';
import {PNG} from 'pngjs';
const test=base.extend<{audit:{requests:{url:string;status?:number;error?:string}[];errors:string[];unexpected:string[]}}>({
  audit:[async({page,context,browser},use,info)=>{
    const audit={requests:[] as {url:string;status?:number;error?:string}[],errors:[] as string[],unexpected:[] as string[],console:[] as {type:string;text:string}[]};
    const allowed=new Set([new URL(process.env.MAPS_ASSET_CLIENT!).origin,new URL(process.env.MAPS_ASSET_ORIGIN!).origin]);
    await context.route('**/*',async route=>{const u=new URL(route.request().url());if(!allowed.has(u.origin)){audit.unexpected.push(u.href);await route.abort('blockedbyclient');}else await route.continue();});
    page.on('pageerror',e=>audit.errors.push(e.message));page.on('response',r=>audit.requests.push({url:r.url(),status:r.status()}));page.on('requestfailed',r=>audit.requests.push({url:r.url(),error:r.failure()?.errorText}));
    page.on('console',m=>{audit.console.push({type:m.type(),text:m.text()});if(m.type()==='error')audit.errors.push(m.text());});
    await use(audit);
    await fs.mkdir(info.outputDir,{recursive:true});const p=info.outputPath('diagnostics.json');await fs.writeFile(p,JSON.stringify({browser:browser.version(),project:info.project.name,...audit},null,2));await info.attach('diagnostics',{path:p,contentType:'application/json'});
    if(!page.isClosed())await info.attach('final-view',{body:await page.screenshot(),contentType:'image/png'});
    expect(audit.unexpected).toEqual([]);
  },{auto:true}]
});
test('streets and dark render licensed local scripts, sprites and seven-layer style',async({page,audit},info)=>{
  await page.goto(process.env.MAPS_ASSET_CLIENT!);
  await expect(page.getByRole('status')).toHaveText('Streets map ready — local labels and icons loaded.',{timeout:20000});
  await page.getByText('Rendered evidence',{exact:true}).click();
  const observed=JSON.parse(await page.locator('#observed').innerText());
  expect(observed.rows.roads.some((f:any)=>f.id==='osm:way:1')).toBe(true);
  expect(observed.rows['place-labels'].some((f:any)=>f.properties['name:hi']==='परीक्षण'&&f.properties['name:kn']==='ಪರೀಕ್ಷೆ')).toBe(true);
  expect(observed.rows.pois.some((f:any)=>f.id==='osm:node:2')).toBe(true);
  for(const layer of ['land','water','buildings','roads','place-labels','pois'])expect(observed.rows[layer].length,layer).toBeGreaterThan(0);
  await info.attach('rendered-features',{body:Buffer.from(JSON.stringify(observed,null,2)),contentType:'application/json'});
  await page.getByText('Rendered evidence',{exact:true}).click();
  await expect(page.locator('.maplibregl-ctrl-attrib')).toContainText('self-authored synthetic fixture');
  await expect(page.getByText('Terrain and satellite unavailable',{exact:false})).toBeVisible();
  await page.screenshot({path:info.outputPath('streets.png'),fullPage:true});
  const before=await page.locator('canvas').screenshot();
  await page.getByRole('button',{name:'Dark',exact:true}).click();
  await expect(page.getByRole('status')).toHaveText('Dark map ready — local labels and icons loaded.',{timeout:20000});
  await expect(page.getByRole('button',{name:'Dark',exact:true})).toHaveAttribute('aria-pressed','true');
  const after=await page.locator('canvas').screenshot();
  expect(PNG.sync.read(after).data.equals(PNG.sync.read(before).data)).toBe(false);
  await page.screenshot({path:info.outputPath('dark.png'),fullPage:true});
  for(const path of ['/glyphs/','NotoSansDevanagari-Regular.ttf','NotoSansKannada-Regular.ttf','/sprites/poi','/tiles/14/'])expect(audit.requests.some(r=>r.url.includes(path)&&r.status===200),path).toBe(true);
  // The map gets only checked bytes: every asset is downloaded once per style, at the address the release lists.
  const downloads=audit.requests.map(r=>r.url).filter(u=>/\/assets\/[a-f0-9]{64}\/(?:glyphs|fonts|sprites|styles)\//.test(u));
  expect(downloads.filter(u=>/\/glyphs\//.test(u)).every(u=>/\/glyphs\/\d+-\d+\.pbf$/.test(u))).toBe(true);
  expect(downloads.filter(u=>u.endsWith('/styles/streets.json'))).toHaveLength(1);expect(downloads.filter(u=>u.endsWith('/styles/dark.json'))).toHaveLength(1);
  for(const u of new Set(downloads))expect(downloads.filter(x=>x===u).length,u).toBeLessThanOrEqual(2);
  await page.getByRole('button',{name:'North and south fixture view',exact:true}).click();
  await page.getByText('Rendered evidence',{exact:true}).click();
  await expect.poll(async()=>{const v=JSON.parse(await page.locator('#observed').innerText());return v.rows['place-labels'].some((f:any)=>f.id==='osm:node:3');}).toBe(true);
  const directional=JSON.parse(await page.locator('#observed').innerText()).rows['place-labels'];
  const north=directional.find((f:any)=>f.id==='osm:node:3'),south=directional.find((f:any)=>f.id==='osm:node:1');expect(north.properties.name).toBe('Synthetic Corner');expect(south.properties.name).toBe('Synthetic City');
  expect(Math.abs(north.geometry.coordinates[1]-12.9831477)).toBeLessThan(.00002);expect(Math.abs(south.geometry.coordinates[1]-12.974)).toBeLessThan(.00002);expect(north.screen.y).toBeLessThan(south.screen.y);expect(directional.filter((f:any)=>f.id==='osm:node:3')).toHaveLength(1);
  await info.attach('north-south-rendered',{body:Buffer.from(JSON.stringify(directional,null,2)),contentType:'application/json'});
  expect(audit.errors).toEqual([]);
});
for(const resource of ['glyph','sprite','font'])test('missing '+resource+' is diagnosed and restored through Retry',async({page,context,audit})=>{
  const fragment=resource==='glyph'?'/glyphs/0-255.pbf':resource==='sprite'?'/sprites/poi':'/fonts/NotoSansKannada-Regular.ttf';
  let deny=true;
  await context.route('**/*',async route=>{if(deny&&route.request().url().includes(fragment))await route.fulfill({status:404,contentType:'text/plain',body:'Owned missing asset fixture'});else await route.fallback();});
  await page.goto(process.env.MAPS_ASSET_CLIENT!);await expect(page.getByRole('status')).toContainText('Map asset unavailable:',{timeout:15000});
  await expect(page.getByRole('status')).toContainText(fragment.slice(fragment.lastIndexOf('/')+1));
  expect(audit.requests.some(r=>r.url.includes(fragment)&&r.status===404)).toBe(true);
  deny=false;await page.getByRole('button',{name:'Retry map resources',exact:true}).click();
  await expect(page.getByRole('status')).toHaveText('Streets map ready — local labels and icons loaded.',{timeout:20000});
  await page.getByText('Rendered evidence',{exact:true}).click();
  const rows=JSON.parse(await page.locator('#observed').innerText()).rows;
  expect(rows['place-labels'].some((f:any)=>f.properties['name:kn']==='ಪರೀಕ್ಷೆ')).toBe(true);expect(rows.pois.length).toBeGreaterThan(0);
  expect(audit.errors.every(e=>e.includes('404'))).toBe(true);
});
