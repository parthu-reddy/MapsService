// P13-T025 warmed renderer: one Chromium context (its HTTP cache kept across steps) renders, on each stdin line
// {"name":..., "style":URL}, the style the harness read from GET /api/v1/capabilities, and answers one JSON line with
// every stack request of that step, the style's TileJSON URL and the bounds MapLibre loaded from it.
// No request interception (Playwright routing disables the HTTP cache); foreign origins are reported afterwards.
// Usage: node cache_render.mjs CONFIG_JSON OUT_DIR    (stdin: JSON lines; {"quit":true} ends)
import http from 'node:http';
import readline from 'node:readline';
import {readFile, writeFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
const [configPath, outDir] = process.argv.slice(2);
const config = JSON.parse(await readFile(configPath, 'utf8'));
const require = createRequire(config.e2e + '/package.json');
const {chromium} = require('@playwright/test');
const dist = config.maplibre;
const files = {'/maplibre-gl.css': [dist + '/maplibre-gl.css', 'text/css']};
for (const name of ['maplibre-gl.mjs', 'maplibre-gl-shared.mjs', 'maplibre-gl-worker.mjs']) files['/' + name] = [dist + '/' + name, 'text/javascript'];
const page = `<!doctype html><meta charset="utf-8"><title>Warmed client</title><link rel="stylesheet" href="/maplibre-gl.css">
<style>html,body,#map{margin:0;width:100%;height:100%}</style><div id="map"></div>
<script type="module">import {Map} from '/maplibre-gl.mjs';const style=new URLSearchParams(location.search).get('style');
window.result=new Promise((ok,fail)=>{const map=new Map({container:'map',style,center:[77.6,12.977],zoom:15});
map.on('error',e=>fail(String(e.error&&e.error.message||e)));map.once('idle',()=>{const f=map.queryRenderedFeatures();const s=map.getSource('basemap');
ok({features:f.length,layers:[...new Set(f.map(x=>x.layer.id))].sort(),tilejson:map.getStyle().sources.basemap.url,bounds:s&&s.bounds||null})});});</script>`;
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
// The local Caddy CA is a fixture TLS exception, not production TLS acceptance.
const context = await browser.newContext({ignoreHTTPSErrors: true, viewport: {width: 900, height: 700}});
let step = null;
context.on('requestfinished', async r => {
  if (!step) return;
  const response = await r.response();
  step.requests.push({url: r.url(), status: response && response.status(), cookie: (await r.allHeaders()).cookie ?? null});
});
context.on('requestfailed', r => { if (step) step.requests.push({url: r.url(), failure: r.failure()?.errorText}); });
const tab = await context.newPage();
tab.on('console', m => { if (step && m.type() === 'error') step.console_errors.push(m.text()); });
tab.on('pageerror', e => { if (step) step.page_errors.push(e.message); });
const lines = readline.createInterface({input: process.stdin});
const answer = value => process.stdout.write(JSON.stringify(value) + '\n');
answer({ready: true, client, browser: browser.version()});
for await (const line of lines) {
  const command = JSON.parse(line);
  if (command.quit) break;
  step = {name: command.name, style: command.style, requests: [], console_errors: [], page_errors: []};
  try {
    await tab.goto(client + '/?style=' + encodeURIComponent(command.style));
    await tab.waitForFunction(() => window.result !== undefined, null, {timeout: 20000});
    step.result = await tab.evaluate(() => Promise.race([window.result, new Promise((_, f) => setTimeout(() => f('render timeout'), 30000))]));
    await tab.waitForTimeout(500);
    await tab.screenshot({path: outDir + '/P13-T025-render-' + command.name + '.png'});
  } catch (e) {
    step.error = String(e && e.message || e);
  }
  const done = step;
  step = null;
  done.foreign = done.requests.filter(r => !r.url.startsWith(client) && !r.url.startsWith(config.origin)).map(r => r.url);
  answer(done);
}
await browser.close();
server.close();
process.exit(0);
