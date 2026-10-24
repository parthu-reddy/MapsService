import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';

const require = createRequire(new URL('../../experiments/P02/package.json', import.meta.url));
const { VectorTile } = await import(require.resolve('@mapbox/vector-tile'));
const { PbfReader } = await import(require.resolve('pbf'));
const input = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const schema = JSON.parse(readFileSync(process.argv[3], 'utf8'));
const cap = Number(process.argv[4]);
const canonical = value => Array.isArray(value) ? value.map(canonical) : value && typeof value === 'object'
  ? Object.fromEntries(Object.keys(value).sort().map(key => [key, canonical(value[key])])) : value;
const decoded = [];
for (const item of input) {
  const tile = new VectorTile(new PbfReader(Buffer.from(item.base64, 'base64')));
  const layers = {};
  let count = 0;
  for (const name of Object.keys(tile.layers).sort()) {
    const layer = tile.layers[name], contract = schema.layers[name];
    assert.ok(contract, 'unknown source-layer ' + name);
    assert.equal(layer.version, 2); assert.equal(layer.extent, schema.extent);
    const seen = new Set();
    layers[name] = [];
    for (let i = 0; i < layer.length; i++) {
      const f = layer.feature(i), props = f.properties;
      assert.equal(f.type, contract.geometry_type);
      assert.ok(f.id === undefined || f.id === 0, 'native unsafe identity');
      for (const [key, type] of Object.entries(schema.common_required)) assert.equal(typeof props[key], type);
      const allowed = { ...schema.common_required, ...schema.common_optional, ...contract.optional };
      for (const [key, value] of Object.entries(props)) assert.equal(typeof value, allowed[key], 'unknown/mistyped property ' + key);
      assert.match(props.osm_type, /^(node|way|relation)$/);
      assert.match(props.osm_id, /^[1-9][0-9]*$/);
      assert.equal(props.feature_ref, `osm:${props.osm_type}:${props.osm_id}`);
      assert.ok(!seen.has(props.feature_ref), 'duplicate ID within tile layer'); seen.add(props.feature_ref);
      const min = contract.minzoom_by_class?.[props.class] ?? contract.minzoom;
      assert.ok(item.z >= min && item.z <= contract.maxzoom, 'zoom behaviour');
      const geometry = f.loadGeometry().map(part => part.map(p => [p.x, p.y]));
      assert.ok(geometry.length > 0);
      for (const part of geometry) {
        assert.ok(part.length >= (f.type === 3 ? 4 : f.type === 2 ? 2 : 1));
        for (const p of part) for (const n of p) assert.ok(Number.isInteger(n) && n >= -128 && n <= 4224, 'clip extent');
        if (f.type === 3) assert.deepEqual(part[0], part.at(-1));
      }
      layers[name].push(canonical({ properties: props, geometry })); count++;
    }
    layers[name].sort((a,b) => JSON.stringify(a).localeCompare(JSON.stringify(b), 'en'));
  }
  assert.ok(count <= cap, `dense tile ${item.z}/${item.x}/${item.y}: ${count} > ${cap}; reject whole candidate`);
  decoded.push({ z:item.z, x:item.x, y:item.y, layers });
}
decoded.sort((a,b) => a.z-b.z || a.x-b.x || a.y-b.y);
process.stdout.write(JSON.stringify(canonical({ schema: schema.id, tiles: decoded }), null, 2) + '\n');
