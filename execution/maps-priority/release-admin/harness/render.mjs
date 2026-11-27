// Independent second-origin MapLibre client for P15-T024: a page served from its own origin renders the stack's
// public style with no app code, cookies or credentials, and reports every request it made.
// Usage: node render.mjs CONFIG_JSON OUT_JSON SCREENSHOT_PNG
import http from 'node:http';
import {readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
const [configPath, outPath, screenshot] = process.argv.slice(2);
const config = JSON.parse(await readFile(configPath, 'utf8'));
const require = createRequire(config.e2e + '/package.json');
const {chromium} = require('@playwright/test');
const dist = config.maplibre;
const files = {'/maplibre-gl.css': [dist + '/maplibre-gl.css', 'text/css']};
for (const name of ['maplibre-gl.mjs', 'maplibre-gl-shared.mjs', 'maplibre-gl-worker.mjs']) files['/' + name] = [dist + '/' + name, 'text/javascript'];
const page = `<!doctype html><meta charset="utf-8"><title>Independent client</title><link rel="stylesheet" href="/maplibre-gl.css">
<style>html,body,#map{margin:0;width:100%;height:100%}</style><div id="map"></div>
<script type="module">import {Map} from '/maplibre-gl.mjs';window.result=new Promise((ok,fail)=>{const map=new Map({container:'map',style:${JSON.stringify(config.style)},center:[77.6,12.977],zoom:15});
map.on('error',e=>fail(String(e.error&&e.error.message||e)));map.once('idle',()=>{const f=map.queryRenderedFeatures();
ok({features:f.length,layers:[...new Set(f.map(x=>x.layer.id))].sort(),sources:Object.keys(map.getStyle().sources)})});});</script>`;
const server = http.createServer(async (req, res) => {
  const path = new URL(req.url, 'http://client.invalid').pathname;
  if (path === '/') { res.writeHead(200, {'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store'}); res.end(page); return; }
  const file = files[path];
  if (!file) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, {'Content-Type': file[1], 'Cache-Control': 'no-store'}); res.end(await readFile(file[0]));
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const client = 'http://127.0.0.1:' + server.address().port;
const browser = await chromium.launch();
const out = {client, stack: config.origin, browser: browser.version(), requests: [], console: [], page_errors: [], unexpected: []};
try {
  // The local Caddy CA is a fixture TLS exception, not production TLS acceptance.
  const context = await browser.newContext({ignoreHTTPSErrors: true, viewport: {width: 900, height: 700}});
  await context.route('**/*', route => {
    const origin = new URL(route.request().url()).origin;
    if (origin !== client && origin !== config.origin) { out.unexpected.push(route.request().url()); return route.abort('blockedbyclient'); }
    return route.continue();
  });
  const tab = await context.newPage();
  tab.on('console', m => out.console.push({type: m.type(), text: m.text()}));
  tab.on('pageerror', e => out.page_errors.push(e.message));
  tab.on('requestfinished', async r => {
    const response = await r.response();
    const headers = await r.allHeaders();
    out.requests.push({url: r.url(), method: r.method(), status: response && response.status(), request_origin: headers.origin ?? null,
      cookie: headers.cookie ?? null, authorization: headers.authorization ?? null,
      allow_origin: response && (await response.allHeaders())['access-control-allow-origin'] || null,
      content_type: response && (await response.allHeaders())['content-type'] || null});
  });
  tab.on('requestfailed', r => out.requests.push({url: r.url(), method: r.method(), failure: r.failure()?.errorText}));
  await tab.goto(client + '/');
  await tab.waitForFunction(() => window.result !== undefined, null, {timeout: 20000});
  out.result = await tab.evaluate(() => Promise.race([window.result, new Promise((_, f) => setTimeout(() => f('render timeout'), 30000))]));
  await tab.screenshot({path: screenshot});
  out.cookies = await context.cookies();
} catch (e) {
  out.error = String(e && e.message || e);
} finally {
  await browser.close();
  server.close();
  await writeFile(outPath, JSON.stringify(out, null, 2) + '\n');
}
process.exit(out.error ? 1 : 0);
