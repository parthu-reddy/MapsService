// Validate live signed-in answers with the browser's own checkers (CP-095), as web_directions_check.mjs does for routes:
// saved areas with apps/web/src/areas/saved.ts savedSnapshot, metadata records with apps/web/src/metadata/client.ts
// snapshot, relation pages with apps/web/src/map/relations.ts checkAnalysis.
// stdin: {"areas": [<area body>...], "metadata": [<record body>...], "relations": [{"value": <page>, "candidates": [id...]}...]}
// stdout: one line per input, in that order: "accepted <kind> <index>" or "refused <kind> <index>".
import {registerHooks} from 'node:module';
import {fileURLToPath} from 'node:url';
const root = fileURLToPath(new URL('../../', import.meta.url));
const web = new URL('apps/web/src/', new URL('file://' + root)).href;
// The web sources import siblings without an extension and read Vite's import.meta.env at module level.
registerHooks({
  resolve(specifier, context, next) {
    const relative = specifier.startsWith('.') && !/\.[a-z]+$/.test(specifier) && context.parentURL?.startsWith(web);
    return next(relative ? specifier + '.ts' : specifier, context);
  },
  load(url, context, next) {
    const loaded = next(url, context);
    if (!url.startsWith(web)) return loaded;
    const source = 'import.meta.env={BASE_URL:"/",VITE_MAPS_AUTH_MODE:"maps-session"};' + String(loaded.source);
    return {...loaded, source};
  },
});
const {savedSnapshot} = await import(web + 'areas/saved.ts');
const {snapshot} = await import(web + 'metadata/client.ts');
const {checkAnalysis} = await import(web + 'map/relations.ts');
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {areas = [], metadata = [], relations = []} = JSON.parse(input);
for (const [i, value] of areas.entries()) {
  try { await savedSnapshot(value); console.log('accepted area ' + i); } catch { console.log('refused area ' + i); }
}
for (const [i, value] of metadata.entries()) {
  try { await snapshot(value); console.log('accepted metadata ' + i); } catch { console.log('refused metadata ' + i); }
}
for (const [i, {value, candidates}] of relations.entries()) {
  try { checkAnalysis(value, candidates, null); console.log('accepted relations ' + i); } catch { console.log('refused relations ' + i); }
}
