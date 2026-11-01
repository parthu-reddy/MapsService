import {test,expect} from '@playwright/test';
import {readFileSync} from 'node:fs';
test('identical rendered PMTiles viewport separates logical tiles browser ranges edge and origin bytes',async({page,browser,request},info)=>{
  const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
  const phases:any[]=[],network:any[]=[],captures:Promise<void>[]=[];
  const observe=(p:any)=>p.on('response',(response:any)=>{
    if(new URL(response.url()).pathname==='/archive')captures.push(response.body().then((body:Buffer)=>{network.push({status:response.status(),range:response.request().headers()['range'],bytes:body.length});}));
  });
  observe(page);
  const counters=async()=>JSON.parse(readFileSync(process.env.MAPS_ACCOUNTING_COUNTERS!,'utf8'));
  const snapshot=async(p=page)=>JSON.parse(await p.locator('#report').textContent()||'null');
  const ready=async(p=page)=>expect(p.getByRole('status')).toHaveText('Ready',{timeout:25000});
  const before=await counters();await page.goto(process.env.MAPS_ACCOUNTING_URL!);await ready();const cold=await snapshot();const coldEnd=await counters();
  expect(cold.refs).toContain('osm:way:1');expect(cold.logical.length).toBeGreaterThan(0);
  const nonempty=cold.logical.filter((x:any)=>x.decoded_sha256);expect(nonempty.length).toBeGreaterThan(0);
  const coldRequests=coldEnd.browser_ranges-before.browser_ranges;
  expect(coldRequests).toBeGreaterThan(nonempty.length);expect(coldEnd.origin_reads-before.origin_reads).toBe(coldRequests);
  expect(coldEnd.origin_bytes-before.origin_bytes).toBe(coldEnd.browser_bytes-before.browser_bytes);
  phases.push({name:'cold_browser_cold_edge',client:cold,before,after:coldEnd});
  await page.getByRole('button',{name:'Repeat identical viewport'}).click();await ready();const warm=await snapshot(),warmEnd=await counters();
  expect(warm.refs).toEqual(cold.refs);expect(warm.logical.map((x:any)=>x.key).sort()).toEqual(cold.logical.map((x:any)=>x.key).sort());
  expect(warm.logical.every((x:any)=>x.cache_hit)).toBe(true);expect(warmEnd.browser_ranges).toBe(coldEnd.browser_ranges);expect(warmEnd.origin_reads).toBe(coldEnd.origin_reads);
  phases.push({name:'warm_browser_reader_warm_edge',client:warm,before:coldEnd,after:warmEnd});
  const context=await browser.newContext();const next=await context.newPage();observe(next);next.on('pageerror',e=>errors.push(e.message));
  try {
    await next.goto(process.env.MAPS_ACCOUNTING_URL!);await ready(next);const edgeWarm=await snapshot(next),edgeEnd=await counters();
    expect(edgeWarm.refs).toEqual(cold.refs);expect(edgeWarm.logical.map((x:any)=>x.key).sort()).toEqual(cold.logical.map((x:any)=>x.key).sort());
    expect(edgeEnd.browser_ranges-warmEnd.browser_ranges).toBe(coldRequests);expect(edgeEnd.origin_reads).toBe(warmEnd.origin_reads);
    expect(edgeEnd.edge_hits-warmEnd.edge_hits).toBe(coldRequests);expect(edgeEnd.browser_bytes-warmEnd.browser_bytes).toBe(coldEnd.browser_bytes-before.browser_bytes);
    phases.push({name:'cold_browser_warm_edge',client:edgeWarm,before:warmEnd,after:edgeEnd});
    await Promise.all(captures);
    expect((await request.post(new URL('/__clear_edge',process.env.MAPS_ACCOUNTING_URL!).href)).status()).toBe(204);
    await page.getByRole('button',{name:'Repeat identical viewport'}).click();await ready();const browserWarmEdgeCold=await snapshot(),last=await counters();
    expect(browserWarmEdgeCold.refs).toEqual(cold.refs);expect(browserWarmEdgeCold.logical.map((x:any)=>x.key).sort()).toEqual(cold.logical.map((x:any)=>x.key).sort());
    expect(browserWarmEdgeCold.logical.every((x:any)=>x.cache_hit)).toBe(true);expect(last).toEqual(edgeEnd);
    phases.push({name:'warm_browser_reader_cold_edge',client:browserWarmEdgeCold,before:edgeEnd,after:last});
    expect(network.length).toBe(last.browser_ranges-before.browser_ranges);
    expect(network.reduce((sum,r)=>sum+r.bytes,0)).toBe(last.browser_bytes-before.browser_bytes);
    expect(network.every(r=>r.status===206&&r.range.startsWith('bytes='))).toBe(true);
    expect(edgeEnd.credentials).toBe(0);expect(edgeEnd.failed).toBe(0);expect(errors).toEqual([]);
  } finally {await Promise.all(captures);await context.close();await info.attach('tile-range-accounting',{body:JSON.stringify({phases,network,errors},null,2),contentType:'application/json'});}
  await info.attach('rendered-map',{body:await page.screenshot(),contentType:'image/png'});
});
