#!/usr/bin/env node
// Renders the shared glass kit over the real map colours in Chromium and WebKit, checks what jsdom cannot (layout, touch, the
// opaque fallbacks), and photographs it in light, dark and opaque.
//
//   node scripts/testing/glass_gallery.mjs --labouffe DIR --out DIR [--shots-only]
//
// Browsers come from PLAYWRIGHT_BROWSERS_PATH (this repository keeps the pinned ones in .tools/playwright-browsers).
// DIR is a FoodDeliveryAppUI checkout with npm ci done and packages/labouffe-ui built. Its esbuild
// is used, with the Playwright pinned in tests/e2e (npm --prefix tests/e2e ci), so this script installs nothing. Exits 1 if a check fails. Phase 2 of LiquidGlassMapsUX, P2.8.
import {execFileSync} from 'node:child_process';
import {createServer} from 'node:http';
import {createRequire} from 'node:module';
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';

const HERE = dirname(fileURLToPath(import.meta.url)), ROOT = resolve(HERE, '../..');
const {values: args} = parseArgs({options: {labouffe: {type: 'string'}, out: {type: 'string'}, 'shots-only': {type: 'boolean'}}});
if (!args.labouffe || !args.out) { console.error('needs --labouffe DIR and --out DIR'); process.exit(2); }
const labouffe = resolve(args.labouffe), out = resolve(args.out), pkg = join(labouffe, 'packages/labouffe-ui');
const require = createRequire(join(labouffe, 'package.json'));
const esbuild = require('esbuild'), {chromium, webkit} = createRequire(join(ROOT, 'tests/e2e/package.json'))('@playwright/test');
mkdirSync(out, {recursive: true});

// The colours come from the same source build as liquid_glass_ux.py's contrast check.
const STYLES = `import importlib.util,json,sys
s=importlib.util.spec_from_file_location('g','scripts/testing/liquid_glass_ux.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
print(json.dumps({where:colour for colour,where in g.map_colours(g.ROOT).items()}))`;
const painted = JSON.parse(execFileSync('python3', ['-c', STYLES], {cwd: ROOT, encoding: 'utf8'}));
const palette = theme => {
  const of = (layer, spare) => painted[`${theme} ${layer}`] ?? spare;
  return {ground: of('background', '#f5f2e9'), land: of('land'), water: of('water'), building: of('buildings', '#49515b'),
    road: of('roads-local', '#ffffff'), major: of('roads-major', '#e0bc79')};
};

const bundle = theme => esbuild.buildSync({
  entryPoints: [join(HERE, 'glass_gallery/page.tsx')], bundle: true, write: false, format: 'esm', jsx: 'automatic', logLevel: 'error',
  alias: {'@labouffe/ui': join(pkg, 'dist/index.js')}, nodePaths: [join(labouffe, 'node_modules')],
  define: {COLOURS: JSON.stringify(palette(theme)), 'process.env.NODE_ENV': '"production"'},
}).outputFiles[0].text;
const files = {'/streets.js': bundle('streets'), '/dark.js': bundle('dark'), '/kit.css': readFileSync(join(pkg, 'dist/labouffe-ui.css'), 'utf8')};
const server = createServer((request, response) => {
  const url = new URL(request.url, 'http://x');
  const file = files[url.pathname];
  response.setHeader('content-type', url.pathname.endsWith('.js') ? 'text/javascript' : url.pathname.endsWith('.css') ? 'text/css' : 'text/html');
  response.end(file ?? `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,viewport-fit=cover">
<title>Glass kit</title><link rel="stylesheet" href="/kit.css"><body style="margin:0;font-family:var(--font-sans)"><div id="root"></div>
<script type="module" src="/${url.searchParams.get('theme') === 'dark' ? 'dark' : 'streets'}.js"></script>`);
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
const origin = `http://127.0.0.1:${server.address().port}`;
const PHONE = {viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true, deviceScaleFactor: 2};
const DESKTOP = {viewport: {width: 1180, height: 780}};
const results = [];
const check = (name, ok, detail = '') => { results.push({name, ok, detail}); console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail === '' ? '' : `: ${detail}`}`); };

const [browser, safari] = await Promise.all([chromium.launch(), webkit.launch()]);
try {
  const open = async (device, search = '', features = [], engine = browser) => {
    const context = await engine.newContext(device), page = await context.newPage();
    page.setDefaultTimeout(8000);
    page.on('pageerror', error => check('no page error', false, error.message));
    const cdp = engine === browser ? await context.newCDPSession(page) : null;
    if (features.length) await cdp.send('Emulation.setEmulatedMedia', {features});
    await page.goto(`${origin}/?${search}`);
    await page.getByRole('region', {name: 'Place'}).waitFor();
    await page.waitForTimeout(400);
    return {page, cdp, close: () => context.close()};
  };
  const top = page => page.getByRole('region', {name: 'Place'}).evaluate(e => Math.round(e.getBoundingClientRect().top));
  const settled = async page => { let last; for (let i = 0; i < 40; i++) { const now = await top(page); if (now === last) return now; last = now; await page.waitForTimeout(100); } throw new Error('the sheet never settled'); };

  const LOOKS = [['light', 'theme=light', []], ['dark', 'theme=dark', []],
    ['opaque-light', 'theme=light', [{name: 'prefers-reduced-transparency', value: 'reduce'}]],
    ['opaque-dark', 'theme=dark', [{name: 'prefers-reduced-transparency', value: 'reduce'}]]];
  await Promise.all(LOOKS.flatMap(([name, search, features]) => [['phone', PHONE], ['desktop', DESKTOP]].map(async ([size, device]) => {
    const {page, close} = await open(device, search, features);
    await page.screenshot({path: join(out, `${size}-${name}.png`)});
    const glass = await page.getByRole('region', {name: 'Place'}).evaluate(e => { const s = getComputedStyle(e); return {fill: s.backgroundColor, blur: s.backdropFilter, rim: getComputedStyle(e, '::before').backgroundImage}; });
    const opaque = name.startsWith('opaque');
    check(`${size} ${name}: glass is ${opaque ? 'opaque, without blur or rim' : 'translucent, blurred and rimmed'}`,
      opaque ? !glass.fill.startsWith('rgba') && glass.blur === 'none' && glass.rim === 'none'
        : glass.fill.startsWith('rgba') && glass.blur.includes('blur(22px)') && glass.rim.includes('gradient'), JSON.stringify(glass));
    await close();
  })));

  // Every other component, open at once.
  await Promise.all([['light', PHONE], ['dark', DESKTOP]].flatMap(([theme, device]) => [['', browser], ['-webkit', safari]].map(async ([suffix, engine]) => {
    const {page, close} = await open(device, `theme=${theme}&toast`, [], engine);
    await page.mouse.click(device === PHONE ? 300 : 700, 330, {button: 'right'});
    await page.getByRole('menu', {name: 'Map actions'}).waitFor();
    await page.waitForTimeout(400);
    await page.screenshot({path: join(out, `kit-menu-${theme}${suffix}.png`)});
    await page.keyboard.press('Escape');
    await page.getByRole('combobox').fill('cub');
    await page.waitForTimeout(300);
    await page.screenshot({path: join(out, `kit-search-${theme}${suffix}.png`)});
    await close();
  })));

  if (!args['shots-only']) {
    // What a press does to focus differs by engine, and jsdom has no layout: both engines, real presses.
    await Promise.all([['chromium', browser], ['webkit', safari]].flatMap(([name, engine]) => [['touch', PHONE], ['mouse', DESKTOP]].map(async ([how, device]) => {
      const at = `${name} ${how}`, {page, close} = await open(device, '', [], engine);
      const press = target => how === 'touch' ? target.tap() : target.click();
      const field = page.getByRole('combobox'), log = () => page.locator('#log').textContent();
      const focused = () => field.evaluate(e => e === document.activeElement);
      await press(field);
      await page.keyboard.type('cubbon');
      await press(page.getByRole('option', {name: 'Cubbon Road'}));
      check(`${at}: a press on a suggestion chooses it`, await log() === 'select Cubbon Road' && await field.inputValue() === 'Cubbon Road', await log());
      check(`${at}: and the field keeps focus, with the list closed`, await focused() && await page.getByRole('listbox').count() === 0);
      await press(page.getByRole('button', {name: 'Clear search'}));
      check(`${at}: clearing keeps focus too`, await focused() && await field.inputValue() === '');
      const layers = page.getByRole('button', {name: 'Layers'});
      await press(layers);
      check(`${at}: a toggle flips`, await layers.getAttribute('aria-pressed') === 'false');
      const chip = page.getByRole('button', {name: 'Restaurants'});
      await press(chip);
      check(`${at}: a control inside the sheet still takes presses`, await chip.getAttribute('aria-pressed') === 'true');
      if (how === 'touch') {
        await press(page.getByRole('button', {name: 'Expand panel'}));
        check(`${at}: so does its handle`, await settled(page) === 8, await top(page));
        await press(page.getByRole('button', {name: 'Collapse panel'}));
        check(`${at}: which collapses it from full to peek`, await settled(page) === 732, await top(page));
        await press(page.getByRole('button', {name: 'Expand panel'}));
        await settled(page);
      }
      const {width, height} = device.viewport;
      await page.mouse.click(width - 3, 300, {button: 'right'});
      const menu = page.getByRole('menu', {name: 'Map actions'});
      await menu.waitFor();
      await page.waitForTimeout(300);
      const box = await menu.boundingBox();
      check(`${at}: a menu at the edge stays on screen`, box.x >= 8 && box.x + box.width <= width - 7.5 && box.y + box.height <= height - 7.5, JSON.stringify(box));
      check(`${at}: with focus on its first item`, await page.evaluate(() => document.activeElement.textContent) === 'Directions to here');
      await page.keyboard.press('ArrowDown');
      await page.keyboard.press('Enter');
      check(`${at}: arrows skip a disabled item and Enter chooses`, (await log()).endsWith('|copy') && await menu.count() === 0, await log());
      await page.mouse.click(width - 3, 300, {button: 'right'});
      await menu.waitFor();
      await page.mouse.click(how === 'touch' ? 100 : 700, 120);
      check(`${at}: a press on the map closes it`, await menu.count() === 0);
      const sizes = await page.locator('[data-lb-ui] button:visible, button[data-lb-ui]:visible').evaluateAll(all => all
        .filter(e => !/panel$/.test(e.getAttribute('aria-label') ?? '')).map(e => {
          // The box, or where presses above and below it land: a small control may take them through a pseudo-element.
          const box = e.getBoundingClientRect(), x = box.x + box.width / 2, y = box.y + box.height / 2;
          const hit = at => e.contains(document.elementFromPoint(x, at));
          return {name: e.getAttribute('aria-label') ?? e.textContent, height: box.height, reach: hit(y - 21.5) && hit(y + 21.5)};
        }));
      const small = sizes.filter(s => s.height < 43.9 && !s.reach);
      check(`${at}: every button takes presses over at least 44px`, sizes.length > 8 && small.length === 0, small.length ? JSON.stringify(small) : sizes.length);
      const row = await page.getByRole('group', {name: 'Nearby'}).evaluate(e => ({scrolls: e.scrollWidth > e.clientWidth, bar: e.offsetHeight - e.clientHeight, fade: e.dataset.fade}));
      check(`${at}: the chip row scrolls sideways, fades at its end and shows no bar`, row.scrolls && row.bar === 0 && row.fade === 'end', JSON.stringify(row));
      await close();
    })));

    const {page, cdp, close} = await open(PHONE);
    const swipe = async (x, from, to, steps = 8, pause = 16) => {
      await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x, y: from}]});
      for (let i = 1; i <= steps; i++) { await cdp.send('Input.dispatchTouchEvent', {type: 'touchMove', touchPoints: [{x, y: from + (to - from) * i / steps}]}); await page.waitForTimeout(pause); }
      await page.waitForTimeout(pause > 16 ? 150 : 0);
      await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
      return settled(page);
    };
    const scroll = () => page.locator('#rows').evaluate(e => Math.round(e.parentElement.scrollTop));
    const reported = async () => Number(await page.locator('#height').textContent());
    check('half rests at half the screen', await settled(page) === 422, await top(page));
    check('and reports that height', await reported() === 422, await reported());
    const bottom = await page.locator('#rows').evaluate(e => Math.round(e.parentElement.getBoundingClientRect().bottom));
    check('the content ends where the screen does', bottom === 844, bottom);
    check('a touch swipe up on the content grows it to full', await swipe(200, 700, 300) === 8, await top(page));
    check('without scrolling it', await scroll() === 0, await scroll());
    await swipe(200, 700, 300, 8, 30);
    check('at full the same swipe scrolls the content', await top(page) === 8 && await scroll() > 100, `top ${await top(page)}, scrolled ${await scroll()}`);
    await swipe(200, 300, 500, 8, 30);
    check('a pull down scrolls it back before the sheet moves', await top(page) === 8, await top(page));
    await page.locator('#rows').evaluate(e => { e.parentElement.scrollTop = 0; });
    check('at the top a pull down moves the sheet', await swipe(200, 200, 560, 8, 30) === 422, await top(page));
    check('a flick on the header drops it to peek', await swipe(200, 450, 520, 3) === 844 - 112, await top(page));
    const handle = page.getByRole('button', {name: 'Expand panel'});
    await handle.tap();
    check('a tap on the handle opens it again', await settled(page) === 422, await top(page));
    await page.mouse.click(200, 100);
    check('the map beside it still takes the pointer', await page.evaluate(() => document.elementFromPoint(200, 100).closest('svg') !== null));
    await close();
    const wide = await open(DESKTOP);
    const card = await wide.page.getByRole('region', {name: 'Place'}).boundingBox();
    check('on a wide screen it is a 380px card under the search field', card.width === 380 && card.x === 16 && card.y === 84, JSON.stringify(card));
    check('as tall as its content', card.height < 600 && card.height > 200 && Number(await wide.page.locator('#height').textContent()) === Math.round(card.height), card.height);
    await wide.close();
  }
} finally {
  await Promise.all([browser.close(), safari.close()]);
  server.close();
}
const failed = results.filter(r => !r.ok).length;
writeFileSync(join(out, 'results.json'), JSON.stringify({labouffe_commit: execFileSync('git', ['-C', labouffe, 'rev-parse', 'HEAD'], {encoding: 'utf8'}).trim(), results}, null, 1));
console.log(`${failed ? 'FAIL' : 'PASS'}: ${results.length - failed} of ${results.length} checks`);
process.exit(failed ? 1 : 0);
