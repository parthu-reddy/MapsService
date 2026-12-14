// Validate live signed-in answers with the browser's own checkers (CP-095), as web_directions_check.mjs does for routes:
// saved areas with apps/web/src/areas/saved.ts savedSnapshot, metadata records with apps/web/src/metadata/client.ts
// snapshot, relation pages with apps/web/src/map/relations.ts checkAnalysis (loaded by web-validators.mjs).
// stdin: {"areas": [<area body>...], "metadata": [<record body>...], "relations": [{"value": <page>, "candidates": [id...]}...]}
// stdout: one line per input, in that order: "accepted <kind> <index>" or "refused <kind> <index>".
import {savedSnapshot, snapshot, checkAnalysis} from './web-validators.mjs';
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
