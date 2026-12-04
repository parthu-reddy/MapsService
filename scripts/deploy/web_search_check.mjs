// Validate live search answers with the browser's own checkers (apps/web/src/map/discovery.ts checkSearchPage and
// sameFeature), as web_directions_check.mjs does for routes (CP-095).
// stdin: {"pages": [<search, reverse or POI page>...], "details": [{"page": <page>, "feature": <its feature>, "detail": <features/{id} page>}...]}
// stdout: one line per page then per detail, "accepted" or "refused <index>".
import {registerHooks} from 'node:module';
import {fileURLToPath} from 'node:url';
registerHooks({resolve(specifier, context, next) {
  return next(['./model', './release'].includes(specifier) && context.parentURL?.endsWith('/discovery.ts') ? specifier + '.ts' : specifier, context);
}});
const root = fileURLToPath(new URL('../../', import.meta.url));
const {checkSearchPage, sameFeature} = await import(root + 'apps/web/src/map/discovery.ts');
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {pages = [], details = []} = JSON.parse(input);
pages.forEach((page, i) => {
  try { checkSearchPage(page); console.log('accepted'); } catch { console.log('refused page ' + i); }
});
// The browser re-reads a chosen result from features/{id} against the page's release and requires the same feature.
details.forEach(({page, feature, detail}, i) => {
  try {
    const checked = checkSearchPage(detail, page.release);
    if (checked.features.length !== 1 || !sameFeature(feature, checked.features[0])) throw Error('changed');
    console.log('accepted');
  } catch { console.log('refused detail ' + i); }
});
