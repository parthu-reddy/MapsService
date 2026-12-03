// Validate a live directions response with the browser's own checker (apps/web/src/map/directions.ts checkDirections).
// stdin: {"request": <the directions body sent>, "response": <the 200 body>}; stdout: "accepted" or "refused".
// national_services_check.py runs it so a server/browser contract mismatch fails the deploy check, not a user's route
// (3 Dec 2026: every route passed the API checks and was refused in the browser over a non-v4 release id).
import {registerHooks} from 'node:module';
import {fileURLToPath} from 'node:url';
registerHooks({resolve(specifier, context, next) {
  return next(['./model', './release'].includes(specifier) && context.parentURL?.endsWith('/directions.ts') ? specifier + '.ts' : specifier, context);
}});
const root = fileURLToPath(new URL('../../', import.meta.url));
const {checkDirections} = await import(root + 'apps/web/src/map/directions.ts');
let input = '';
for await (const chunk of process.stdin) input += chunk;
const {request, response} = JSON.parse(input);
try { checkDirections(response, request); console.log('accepted'); } catch { console.log('refused'); }
