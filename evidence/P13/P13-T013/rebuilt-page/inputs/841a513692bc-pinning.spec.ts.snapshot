import {test, expect} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import {PNG} from 'pngjs';
const origin = process.env.MAPS_POOL_BROWSER_ORIGIN!;
const base = process.env.MAPS_POOL_BASE!;
const run = process.env.MAPS_E2E_RUN_DIR!;
function colored(bytes: Buffer, target: [number,number,number]): number {
  const png = PNG.sync.read(bytes);let count = 0;
  for (let i=0;i<png.data.length;i+=4) if (target.every((v,j)=>Math.abs(png.data[i+j]-v)<16)) count++;
  return count;
}
for (const subject of ['retains old map and all services across switch', 'expiry offers explicit reload to current set']) {
  test(subject, async ({page,context,request}, info) => {
    const faults: string[]=[]; const network: object[]=[];
    page.on('pageerror', e=>faults.push(e.message));
    page.on('response', r=>{if(r.url().includes('/v1/')) network.push({url:r.url(),status:r.status()});});
    const control = await request.post(origin+'/_fixture/publish?set=blue');expect(control.status()).toBe(204);
    await page.goto(origin+base);
    await expect(page.getByRole('status')).toHaveText('Map ready: blue',{timeout:20000});
    await expect.poll(async()=>colored(await page.getByRole('region',{name:'Release pinned map'}).screenshot({scale:'css',animations:'disabled'}),[0,123,141])).toBeGreaterThan(30);
    const switched=await request.post(origin+'/_fixture/publish?set=green');expect(switched.status()).toBe(204);
    const fresh=await context.newPage();await fresh.goto(origin+base);await expect(fresh.getByRole('status')).toHaveText('Map ready: green',{timeout:20000});
    await expect.poll(async()=>colored(await fresh.getByRole('region',{name:'Release pinned map'}).screenshot({scale:'css',animations:'disabled'}),[184,74,34])).toBeGreaterThan(30);
    if (subject.startsWith('retains')) {
      await expect.poll(()=>network.some((x:any)=>x.url.includes('/glyphs/blue/')&&x.status===200)).toBe(true);
      await page.getByRole('button',{name:'Dark style',exact:true}).click();await expect(page.getByRole('status')).toHaveText('Map ready: blue');
      await page.getByRole('button',{name:'Load next area',exact:true}).click();await expect(page.locator('#output')).toHaveText('Area 2: blue');
      await page.locator('canvas').focus();await page.keyboard.press('+');
      await fresh.getByRole('button',{name:'Dark style',exact:true}).click();await expect(fresh.getByRole('status')).toHaveText('Map ready: green');
      await fresh.getByRole('button',{name:'Load next area',exact:true}).click();await expect(fresh.locator('#output')).toHaveText('Area 2: green');
      await fresh.locator('canvas').focus();await fresh.keyboard.press('+');
      await expect.poll(async()=>colored(await page.getByRole('region',{name:'Release pinned map'}).screenshot({scale:'css',animations:'disabled'}),[0,123,141])).toBeGreaterThan(30);
      await expect.poll(async()=>colored(await fresh.getByRole('region',{name:'Release pinned map'}).screenshot({scale:'css',animations:'disabled'}),[184,74,34])).toBeGreaterThan(30);
      await page.getByRole('button',{name:'Search',exact:true}).click();await expect(page.locator('#output')).toHaveText('search: blue');
      await page.getByRole('button',{name:'Calculate route',exact:true}).click();await expect(page.locator('#output')).toHaveText('graph: blue');
      await fresh.getByRole('button',{name:'Search',exact:true}).click();await expect(fresh.locator('#output')).toHaveText('search: green');
      await expect(page.getByRole('status')).toHaveText('Map ready: blue',{timeout:20000});
      const style=network.find((x:any)=>x.url.includes('/tiles/style.json')) as {url:string};expect(style).toBeTruthy();
      const body=await request.get(style.url);const etag=body.headers()['etag'];expect(etag).toMatch(/^"[a-f0-9]{64}"$/);
      const conditional=await request.get(style.url,{headers:{'If-None-Match':etag}});expect(conditional.status()).toBe(304);expect((await conditional.body()).length).toBe(0);
      const oldStyle=await body.json(),oldPrefix=style.url.slice(0,-'style.json'.length);
      const currentContext=await(await request.get(origin+base+'v1/context')).json();const nextPrefix=currentContext.services.tiles;
      const newStyle=await(await request.get(new URL('style.json',nextPrefix.startsWith('http')?nextPrefix:origin+nextPrefix).href)).json();
      expect(oldStyle.glyphs).toContain('/glyphs/blue/');expect(newStyle.glyphs).toContain('/glyphs/green/');expect(oldStyle.sprite).not.toBe(newStyle.sprite);
      const oldSchema=await(await request.get(oldPrefix+'schema.json')).json(),newSchema=await(await request.get(new URL('schema.json',nextPrefix.startsWith('http')?nextPrefix:origin+nextPrefix).href)).json();
      expect(oldSchema.label_attribute).toBe('label');expect(newSchema.label_attribute).toBe('new_label');
      for(const source of [oldStyle,newStyle])for(const asset of [source.glyphs.replace('{fontstack}','Noto%20Sans%20Regular').replace('{range}','0-255'),source.sprite+'.json',source.sprite+'.png']){
        const target=asset.startsWith('http')?asset:origin+asset;const response=await request.get(target);expect(response.status()).toBe(200);expect((await response.body()).length).toBeGreaterThan(0);
        const again=await request.get(target,{headers:{'If-None-Match':response.headers()['etag']}});expect(again.status()).toBe(304);
      }
      await info.attach('old-new-style-schema',{body:JSON.stringify({oldStyle,newStyle,oldSchema,newSchema}),contentType:'application/json'});
      const shots=path.join(run,'review');fs.mkdirSync(shots,{recursive:true});await page.screenshot({path:path.join(shots,info.project.name+'-blue.png'),fullPage:false,scale:'css',animations:'disabled'});
    } else {
      const expired=await request.post(origin+'/_fixture/expire');expect(expired.status()).toBe(204);
      await page.getByRole('button',{name:'Load next area',exact:true}).click();await expect(page.getByRole('status')).toHaveText('RELEASE_RELOAD_REQUIRED');
      await page.getByRole('button',{name:'Reload current map',exact:true}).click();await expect(page.getByRole('status')).toHaveText('Map ready: green',{timeout:20000});
      await page.getByRole('button',{name:'Load next area',exact:true}).click();await expect(page.locator('#output')).toHaveText('Area 2: green');
    }
    await fresh.close();expect(faults).toEqual([]);
    await info.attach('release-network',{body:JSON.stringify(network,null,2),contentType:'application/json'});
  });
}
