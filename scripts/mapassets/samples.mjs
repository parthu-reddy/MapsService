#!/usr/bin/env node
// Photographs the map's look (the national styles of build.py) on real tiles, in both themes. Nothing is served or published.
//
//   node scripts/mapassets/samples.mjs --tiles FILE.mbtiles --out DIR [--only NAME,NAME] [--bundle DIR]
//
// FILE is read only. Needs the packages of apps/web and tests/e2e, and the pinned browsers (.tools/playwright-browsers).
// --bundle photographs another bundle's styles; without it build.py makes one, which needs the glyph files. Exits 1 if
// a map reports an error, or if a script's view was drawn without that script's own font file: a computer's own fonts can
// draw the same letters and hide a missing file.
import {execFileSync} from 'node:child_process';
import {mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync} from 'node:fs';
import {createServer} from 'node:http';
import {createRequire} from 'node:module';
import {tmpdir} from 'node:os';
import {dirname, join, resolve} from 'node:path';
import {DatabaseSync} from 'node:sqlite';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {joinConjuncts} from '../dev/maplibre-assets.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const {values: args} = parseArgs({options: {tiles: {type: 'string'}, out: {type: 'string'}, only: {type: 'string'}, bundle: {type: 'string'}}});
if (!args.tiles || !args.out) { console.error('needs --tiles FILE.mbtiles and --out DIR'); process.exit(2); }
process.env.PLAYWRIGHT_BROWSERS_PATH ??= join(ROOT, '.tools/playwright-browsers');
const {chromium} = createRequire(join(ROOT, 'tests/e2e/package.json'))('@playwright/test');
const maplibre = join(ROOT, 'apps/web/node_modules/maplibre-gl/dist');
// The four zooms the look is judged at, then places that show water, parks and a dense centre.
const VIEWS = {
  'z6-south-india': [77.2, 12.6, 6], 'z10-bengaluru': [77.5946, 12.9716, 10], 'z14-bengaluru': [77.5946, 12.9716, 14],
  'z17-bengaluru': [77.6070, 12.9752, 17], 'z12-mumbai': [72.86, 19.03, 12], 'z14-delhi': [77.2195, 28.6129, 14],
  'z16-kochi': [76.2420, 9.9660, 16],
  // The sea: its colour, its shore and no line where its pieces meet.
  'z4-india': [80, 21, 4], 'z5-maharashtra': [75.5, 18.5, 5.2], 'z8-konkan': [73, 17, 8], 'z10-goa': [73.75, 15.45, 10], 'z13-mumbai': [72.82, 18.95, 13], 'z15-mumbai': [72.823, 18.943, 15],
  // One place for each Indian script, where the tiles hold many local names, and the font that must draw them.
  'devanagari-delhi': [77.1724, 28.7224, 16, 'Devanagari'], 'kannada-bengaluru': [77.6070, 12.9752, 16, 'Kannada'],
  'tamil-chennai': [80.1782, 13.0634, 16, 'Tamil'], 'telugu-hyderabad': [78.4468, 17.4439, 16, 'Telugu'],
  'malayalam-kochi': [76.2935, 9.9634, 16, 'Malayalam'], 'bengali-kolkata': [88.4575, 22.5765, 16, 'Bengali'],
  'gujarati-ahmedabad': [72.5933, 23.0201, 16, 'Gujarati'], 'gurmukhi-ludhiana': [75.8628, 30.8617, 16, 'Gurmukhi'],
  'odia-bhubaneswar': [85.7856, 20.2632, 16, 'Oriya'],
};
const names = args.only ? args.only.split(',') : Object.keys(VIEWS);
for (const name of names) if (!VIEWS[name]) { console.error(`no view ${name}; one of ${Object.keys(VIEWS).join(', ')}`); process.exit(2); }

const scratch = mkdtempSync(join(tmpdir(), 'map-samples-')), bundle = args.bundle ? resolve(args.bundle) : join(scratch, 'bundle');
const db = new DatabaseSync(`${pathToFileURL(realpathSync(args.tiles))}?mode=ro&immutable=1`, {readOnly: true});
const tile = db.prepare('select tile_data from tiles where zoom_level=? and tile_column=? and tile_row=?');
const TYPES = {json: 'application/json', png: 'image/png', ttf: 'font/ttf', pbf: 'application/x-protobuf', mjs: 'text/javascript', css: 'text/css', js: 'text/javascript'};
let origin, served = new Set();
const server = createServer((request, response) => {
  const path = decodeURIComponent(new URL(request.url, 'http://x').pathname), type = TYPES[path.split('.').pop()] ?? 'text/html';
  const send = (body, more = {}) => { response.writeHead(200, {'content-type': type, ...more}); response.end(body); };
  try {
    if (path === '/') return send('<!doctype html><link rel="stylesheet" href="/lib/maplibre-gl.css"><style>html,body,#map{margin:0;height:100%}</style><div id="map"></div>');
    if (path === '/tiles.json') return send(JSON.stringify({tilejson: '3.0.0', tiles: [`${origin}/tiles/{z}/{x}/{y}.pbf`], minzoom: 0, maxzoom: 14}));
    if (path.startsWith('/tiles/')) {
      const [z, x, y] = path.slice(7, -4).split('/').map(Number), row = tile.get(z, x, 2 ** z - 1 - y);
      if (!row) { response.writeHead(204); return response.end(); }
      const zipped = row.tile_data[0] === 0x1f && row.tile_data[1] === 0x8b;
      return send(row.tile_data, zipped ? {'content-encoding': 'gzip'} : {});
    }
    // The worker the site ships, with its repair.
    if (path === '/lib/maplibre-gl-worker.mjs') return send(joinConjuncts(readFileSync(join(maplibre, 'maplibre-gl-worker.mjs'), 'utf8'), '6.15.0'));
    if (path.startsWith('/lib/')) return send(readFileSync(join(maplibre, path.slice(5))));
    const glyphs = path.match(/^\/assets\/glyphs\/[^/]+\/(\d+-\d+\.pbf)$/);
    const body = readFileSync(join(bundle, glyphs ? `glyphs/${glyphs[1]}` : path.replace('/assets/', '')));
    served.add(path);
    send(path.includes('/styles/') ? body.toString().replaceAll('{{ASSETS}}', `${origin}/assets`).replaceAll('{{TILEJSON}}', `${origin}/tiles.json`) : body);
  } catch { response.writeHead(404); response.end(); }
});
let browser, failed = false;
try {
  if (!args.bundle) execFileSync('python3', [join(ROOT, 'scripts/mapassets/build.py'), bundle, '--osm-india-source-sha256', '0'.repeat(64)], {stdio: 'inherit'});
  mkdirSync(resolve(args.out), {recursive: true});
  await new Promise(done => server.listen(0, '127.0.0.1', done));
  origin = `http://127.0.0.1:${server.address().port}`;
  browser = await chromium.launch();
  const page = await (await browser.newContext({viewport: {width: 900, height: 640}, deviceScaleFactor: 2})).newPage();
  let warnings = [];
  page.on('console', message => { if (/font face|glyph range/.test(message.text())) warnings.push(message.text()); });
  for (const name of names) for (const theme of ['streets', 'dark']) {
    served = new Set();
    warnings = [];
    await page.goto(origin);
    const [lng, lat, zoom, script] = VIEWS[name];
    const errors = await page.evaluate(async ({theme, center, zoom}) => {
      const {Map: MapView, setWorkerUrl} = await import('/lib/maplibre-gl.mjs');
      setWorkerUrl('/lib/maplibre-gl-worker.mjs');
      const map = new MapView({container: 'map', style: `/assets/styles/${theme}.json`, center, zoom, fadeDuration: 0, attributionControl: {compact: false}});
      const errors = [];
      map.on('error', event => errors.push(String(event.error?.message ?? event)));
      map.on('styleimagemissing', event => errors.push(`no icon ${event.id}`));
      await Promise.race([new Promise(done => map.once('idle', done)), new Promise(done => setTimeout(() => { errors.push('never idle'); done(); }, 40000))]);
      return [...new Set(errors)];
    }, {theme, center: [lng, lat], zoom});
    errors.push(...warnings);
    if (script && !served.has(`/assets/fonts/NotoSans${script}-Regular.ttf`)) errors.push(`the ${script} font was not used`);
    await page.screenshot({path: join(resolve(args.out), `${name}-${theme}.png`)});
    failed ||= errors.length > 0;
    console.log(`${errors.length ? 'FAIL' : 'PASS'} ${name} ${theme}${errors.length ? `: ${errors.slice(0, 3).join('; ')}` : ''}`);
  }
} finally {
  await browser?.close();
  server.close();
  db.close();
  rmSync(scratch, {recursive: true, force: true});
}
process.exit(failed ? 1 : 0);
