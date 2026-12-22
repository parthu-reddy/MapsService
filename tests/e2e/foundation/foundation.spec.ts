import {test as base,expect,type Page} from '@playwright/test';
import fs from 'node:fs/promises';

// Only HTTP fault responses are substituted in the explicitly labelled fault
// cases. Recovery and normal availability use the real owned Go edge process.
const origins:{origin:string;base:string}[]=JSON.parse(process.env.MAPS_FOUNDATION_ORIGINS!);
const connected='Connected · map data is being prepared';
// The account notice in the header is a status too.
const mapStatus=(page:Page)=>page.getByRole('main').getByRole('status');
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
  test('actual unavailable-release UI and keyboard retry remain honest',async({page,browserName})=>{
    const first=page.waitForResponse(api);await page.goto(url);const response=await first;
    expect(response.status()).toBe(200);expect(response.headers()['x-request-id']).toMatch(/^[a-f0-9]{32}$/);
    const data=await response.json();expect(data.release).toBeNull();
    expect(Object.values(data.features).every((f:any)=>f.available===false)).toBe(true);
    await expect(mapStatus(page)).toHaveText(connected);
    await expect(page.getByLabel('Search the map',{exact:true})).toBeDisabled();
    await expect(page.getByRole('button',{name:'Directions',exact:false})).toBeDisabled();
    await expect(page.getByRole('button',{name:'Postal boundaries',exact:false})).toBeDisabled();
    await expect(page.getByText('Map awaiting a published data release')).toBeVisible();
    await expect(page.locator('canvas')).toHaveCount(0);
    // Exercise each engine's keyboard command for including links in tab order.
    const tab=browserName==='webkit'?'Alt+Tab':'Tab';
    await page.keyboard.press(tab);await expect(page.getByRole('link',{name:'Skip to map status'})).toBeFocused();
    await page.keyboard.press(tab);await expect(page.getByRole('link',{name:'Atlas home'})).toBeFocused();
    await page.keyboard.press(tab);await expect(page.getByRole('button',{name:'Sign in',exact:true})).toBeFocused();
    await page.keyboard.press(tab);const retry=page.getByRole('button',{name:'Check again'});await expect(retry).toBeFocused();
    const next=page.waitForResponse(api);await page.keyboard.press('Enter');const repeated=await next;
    expect(repeated.headers()['x-request-id']).not.toBe(response.headers()['x-request-id']);
    await expect(mapStatus(page)).toHaveText(connected);
    const size=await retry.boundingBox();expect(size!.height).toBeGreaterThanOrEqual(44);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  });
  test('in-flight request shows loading and disables duplicate retry',async({page})=>{
    let release!:()=>void;const barrier=new Promise<void>(resolve=>{release=resolve;});
    await page.route(api,async route=>{await barrier;await route.continue();});
    await page.goto(url);await expect(mapStatus(page)).toHaveText('Checking map availability…');
    await expect(page.getByRole('button',{name:'Checking…'})).toBeDisabled();
    release();await expect(mapStatus(page)).toHaveText(connected);
  });
  test('account outage stays readable and recovers without disrupting public browsing',async({page},info)=>{
    const auth=target.origin+target.base+'api/v1/maps-session/session';
    await page.route(auth,route=>route.fulfill({status:503,contentType:'application/json',body:'{}'}));
    await page.goto(url);await expect(mapStatus(page).filter({hasText:connected})).toBeVisible();
    const account=page.getByLabel('Account',{exact:true});const message=account.getByRole('status');
    await expect(message).toContainText('could not be verified');
    const box=await message.boundingBox();expect(box!.y).toBeGreaterThanOrEqual(0);
    expect(box!.x).toBeGreaterThanOrEqual(0);expect(box!.x+box!.width).toBeLessThanOrEqual(await page.evaluate(()=>window.innerWidth));
    await page.screenshot({path:info.outputPath('account-outage.png'),fullPage:true});
    await page.unroute(auth);await account.getByRole('button',{name:'Check account',exact:true}).click();
    await expect(message).toHaveCount(0);await expect(mapStatus(page)).toHaveText(connected);
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
  });
  for(const fault of ['unavailable','malformed JSON','wrong schema','network failure'])test('synthetic HTTP '+fault+' recovers through rendered retry',async({page})=>{
    await page.route(api,async route=>{
      if(fault==='network failure')await route.abort('connectionfailed');
      else if(fault==='unavailable')await route.fulfill({status:503,contentType:'application/json',body:'{}'});
      else await route.fulfill({status:200,contentType:'application/json',body:fault==='malformed JSON'?'{invalid':'{"api_version":"v1","country_iso":"IN","release":null,"features":{"map":{"available":true}}}'});
    });
    await page.goto(url);await expect(mapStatus(page)).not.toHaveText('Checking map availability…');
    await expect(mapStatus(page)).not.toHaveText(connected);
    await expect(page.getByRole('button',{name:'Check again'})).toBeEnabled();
    await expect(page.getByLabel('Search the map',{exact:true})).toBeDisabled();
    await page.unroute(api);const actual=page.waitForResponse(api);
    await page.getByRole('button',{name:'Check again'}).click();
    expect((await actual).headers()['x-request-id']).toMatch(/^[a-f0-9]{32}$/);
    await expect(mapStatus(page)).toHaveText(connected);
  });
});
