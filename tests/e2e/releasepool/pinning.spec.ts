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
      await page.getByRole('button',{name:'Load next area',exact:true}).click();await expect(page.locator('#output')).toHaveText('Area 2: blue');
      await page.getByRole('button',{name:'Search',exact:true}).click();await expect(page.locator('#output')).toHaveText('search: blue');
      await page.getByRole('button',{name:'Calculate route',exact:true}).click();await expect(page.locator('#output')).toHaveText('graph: blue');
      await fresh.getByRole('button',{name:'Search',exact:true}).click();await expect(fresh.locator('#output')).toHaveText('search: green');
      await expect(page.getByRole('status')).toHaveText('Map ready: blue',{timeout:20000});
      const style=network.find((x:any)=>x.url.includes('/tiles/style.json')) as {url:string};expect(style).toBeTruthy();
      const body=await request.get(style.url);const etag=body.headers()['etag'];expect(etag).toMatch(/^"[a-f0-9]{64}"$/);
      const conditional=await request.get(style.url,{headers:{'If-None-Match':etag}});expect(conditional.status()).toBe(304);expect((await conditional.body()).length).toBe(0);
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
