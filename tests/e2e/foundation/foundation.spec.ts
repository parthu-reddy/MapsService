import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';

// Only HTTP fault responses are substituted in the explicitly labelled fault
// cases. Recovery and normal availability use the real owned Go edge process.
const origins:{origin:string;base:string}[]=JSON.parse(process.env.MAPS_FOUNDATION_ORIGINS!);
const checking='Checking map availability…',unavailable='The map is not available right now. Try again in a moment.';
const mapStatus=(page:Page)=>page.getByRole('status',{name:'Map status'});
const test=base.extend<{audit:void}>({audit:[async({page,context,browser},use,info)=>{
  const diagnostics={project:info.project.name,engine:browser.browserType().name(),version:browser.version(),pageErrors:[] as string[],console:[] as {type:string;text:string}[],network:[] as unknown[],unexpected:[] as string[]};
  const allowed=new Set(origins.map(x=>x.origin));
  await context.route('**/*',async route=>{
    const url=route.request().url();
    if(!allowed.has(new URL(url).origin)){diagnostics.unexpected.push(url);await route.abort('blockedbyclient');}
    else await route.continue();
  });
  // This edge has no account service. Answer as one does for a visitor who never signed in.
  for(const {origin,base} of origins)await context.route(origin+base+'api/v1/maps-session/session',route=>route.fulfill({json:{available:true,authenticated:false,mfa:false}}));
  page.on('pageerror',e=>diagnostics.pageErrors.push(e.message));
  page.on('console',m=>diagnostics.console.push({type:m.type(),text:m.text()}));
  page.on('response',r=>diagnostics.network.push({url:r.url(),status:r.status(),requestID:r.headers()['x-request-id']}));
  page.on('requestfailed',r=>diagnostics.network.push({url:r.url(),failure:r.failure()}));
  await use();
  await fs.mkdir(info.outputDir,{recursive:true});
  const path=info.outputPath('browser-diagnostics.json');await fs.writeFile(path,JSON.stringify(diagnostics,null,2));
  await info.attach('browser-diagnostics',{path,contentType:'application/json'});
  if(!page.isClosed())await info.attach('final-view',{body:await page.screenshot({fullPage:true,timeout:30000}),contentType:'image/png'});
  expect(diagnostics.unexpected).toEqual([]);expect(diagnostics.pageErrors).toEqual([]);
},{auto:true}]});

for(const target of origins)test.describe('base '+target.base,()=>{
  const url=target.origin+target.base;
  const api=target.origin+target.base+'api/v1/capabilities';
  const bootstrap=target.origin+target.base+'api/v1/release/bootstrap';
  const retryButton=(page:Page)=>page.getByRole('button',{name:'Retry map',exact:true});
  test('the unavailable release shows the shell, says so and retries by keyboard',async({page,browserName})=>{
    const first=page.waitForResponse(bootstrap);await page.goto(url);expect((await first).status()).toBe(404);
    // The edge's own answer still says that nothing is released.
    const response=await page.request.get(api);expect(response.status()).toBe(200);expect(response.headers()['x-request-id']).toMatch(/^[a-f0-9]{32}$/);
    const data=await response.json();expect(data.release).toBeNull();
    expect(Object.values(data.features).every((f:any)=>f.available===false)).toBe(true);
    await expect(mapStatus(page)).toHaveText(unavailable);
    // The shell stands, and nothing on it pretends to work.
    await expect(page.getByRole('region',{name:'Map panel'})).toBeVisible();await expect(page.getByRole('button',{name:'Search places or PIN codes',exact:true})).toBeVisible();
    await expect(page.getByRole('button',{name:'Directions',exact:true})).toBeDisabled();
    for(const name of ['Locate me','Tilt map'])await expect(page.getByRole('button',{name,exact:true})).toBeDisabled();
    await expect(page.locator('canvas')).toHaveCount(0);
    // Exercise each engine's keyboard command for including links in tab order.
    const tab=browserName==='webkit'?'Alt+Tab':'Tab';
    await page.keyboard.press(tab);await expect(page.getByRole('link',{name:'Skip to map'})).toBeFocused();
    await page.keyboard.press(tab);await expect(page.getByRole('link',{name:'Skip to search'})).toBeFocused();
    await page.keyboard.press(tab);await expect(page.getByRole('link',{name:'Skip to panel'})).toBeFocused();
    await page.keyboard.press(tab);await expect(page.getByRole('link',{name:'labouffe Maps home'})).toBeFocused();
    const retry=retryButton(page);await retry.focus();
    const next=page.waitForResponse(bootstrap);await page.keyboard.press('Enter');expect((await next).status()).toBe(404);
    await expect(mapStatus(page)).toHaveText(unavailable);
    const size=await retry.boundingBox();expect(size!.height).toBeGreaterThanOrEqual(44);
    // The message covers none of the map's controls.
    const toast=(await page.locator('.map-toast').boundingBox())!,controls=(await page.locator('.map-controls').boundingBox())!;
    expect(toast.x+toast.width<=controls.x||controls.x+controls.width<=toast.x||toast.y+toast.height<=controls.y||controls.y+controls.height<=toast.y,'toast on controls').toBe(true);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
    await page.screenshot({path:test.info().outputPath('unavailable.png')});
  });
  test('in-flight request shows loading and disables duplicate retry',async({page})=>{
    const held:(()=>void)[]=[];
    await page.route(bootstrap,async route=>{await new Promise<void>(resolve=>{held.push(resolve);});await route.continue();});
    await page.goto(url);await expect(page.getByRole('status').filter({hasText:checking})).toBeVisible();
    await expect.poll(()=>held.length).toBe(1);held[0]();await expect(mapStatus(page)).toHaveText(unavailable);
    await retryButton(page).click();await expect(mapStatus(page)).toHaveText(checking);await expect(retryButton(page)).toBeDisabled();
    await expect.poll(()=>held.length).toBe(2);held[1]();await expect(mapStatus(page)).toHaveText(unavailable);await expect(retryButton(page)).toBeEnabled();
  });
  test('account outage stays readable and recovers without disrupting public browsing',async({page},info)=>{
    const auth=target.origin+target.base+'api/v1/maps-session/session';
    await page.route(auth,route=>route.fulfill({status:503,contentType:'application/json',body:'{}'}));
    await page.goto(url);await expect(mapStatus(page)).toHaveText(unavailable);
    await page.getByRole('button',{name:'Account, needs attention',exact:true}).click();
    const account=page.getByLabel('Account',{exact:true});const message=account.getByRole('status');
    await expect(message).toContainText('could not be verified');await message.scrollIntoViewIfNeeded();
    const box=await message.boundingBox();expect(box!.y).toBeGreaterThanOrEqual(0);
    expect(box!.x).toBeGreaterThanOrEqual(0);expect(box!.x+box!.width).toBeLessThanOrEqual(await page.evaluate(()=>window.innerWidth));
    await page.screenshot({path:info.outputPath('account-outage.png'),fullPage:true});
    await page.unroute(auth);await account.getByRole('button',{name:'Check account',exact:true}).click();
    await expect(message).toHaveCount(0);await expect(mapStatus(page)).toHaveText(unavailable);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  });
  for(const fault of ['unavailable','malformed JSON','wrong schema','network failure'])test('synthetic HTTP '+fault+' recovers through rendered retry',async({page})=>{
    await page.route(bootstrap,async route=>{
      if(fault==='network failure')await route.abort('connectionfailed');
      else if(fault==='unavailable')await route.fulfill({status:503,contentType:'application/json',body:'{}'});
      else await route.fulfill({status:200,contentType:'application/json',body:fault==='malformed JSON'?'{invalid':'{"version":1,"base":"/elsewhere/"}'});
    });
    await page.goto(url);await expect(mapStatus(page)).toHaveText(unavailable);
    await expect(retryButton(page)).toBeEnabled();await expect(page.getByRole('button',{name:'Directions',exact:true})).toBeDisabled();
    await page.unroute(bootstrap);const actual=page.waitForResponse(bootstrap);
    await retryButton(page).click();
    expect((await actual).status()).toBe(404);
    await expect(mapStatus(page)).toHaveText(unavailable);await expect(page.locator('canvas')).toHaveCount(0);
  });
});
