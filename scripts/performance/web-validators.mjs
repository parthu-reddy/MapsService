// The browser's own response checkers (CP-095), loaded from apps/web/src as the web app runs them. Shared by
// web_private_check.mjs (Phase 2 smoke) and mixed-public-load.mjs (P14-T005 generator), so live answers are judged by the
// exact code the browser runs, never by a re-statement of it.
// The web sources import siblings without an extension and read Vite's import.meta.env at module level; the hooks add
// the extension and the env object for files under apps/web/src only.
import {registerHooks} from 'node:module';

export const web = new URL('../../apps/web/src/', import.meta.url).href;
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
export const {savedSnapshot, savedPage} = await import(web + 'areas/saved.ts');
export const {snapshot} = await import(web + 'metadata/client.ts');
export const {checkAnalysis} = await import(web + 'map/relations.ts');
export const {checkCode, checkPage, checkPostalPoint} = await import(web + 'map/postal.ts');
export const {checkDirections} = await import(web + 'map/directions.ts');
export const {checkSearchPage, checkPlacesPage} = await import(web + 'map/discovery.ts');
