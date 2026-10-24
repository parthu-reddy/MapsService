import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { gunzipSync } from 'node:zlib';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader } from 'pbf';

const path = process.argv[2];
assert.ok(path, 'Provide the actual MVT path from a PostGIS/Martin run');
let bytes = readFileSync(path);
if (bytes[0] === 0x1f && bytes[1] === 0x8b) bytes = gunzipSync(bytes);
const tile = new VectorTile(new PbfReader(bytes));
const layer = tile.layers.probe_features;
assert.ok(layer, 'Expected named layer');
assert.equal(layer.version, 2);
assert.equal(layer.length, 4, 'One independently listed feature per geometry/label fixture');
const expected = new Map([
  ['road', { type: 2, name: 'Fixture Road' }],
  ['water', { type: 3, name: 'Fixture Lake' }],
  ['building', { type: 3, name: 'Fixture Building' }],
  ['label', { type: 1, name: 'ಪರೀಕ್ಷೆ / परीक्षण' }],
]);
const features = [];
for (let i = 0; i < layer.length; i++) {
  const feature = layer.feature(i);
  const oracle = expected.get(feature.properties.kind);
  assert.ok(oracle, 'Unexpected or duplicate feature kind');
  assert.equal(feature.type, oracle.type);
  assert.equal(feature.properties.name, oracle.name);
  const geometry = feature.loadGeometry();
  assert.ok(geometry.length > 0 && geometry.every(part => part.length > 0));
  expected.delete(feature.properties.kind);
  features.push({ id: feature.id, type: feature.type, properties: feature.properties,
    partCount: geometry.length, coordinates: geometry.map(part => part.map(({x,y}) => [x,y])) });
}
assert.equal(expected.size, 0);
console.log(JSON.stringify({ outcome: 'passed', decoder: '@mapbox/vector-tile@3.0.0 / pbf@5.1.2',
  layer: 'probe_features', extent: layer.extent, features,
  scope: 'Actual PostGIS/Martin tile decoded; no Planetiler archive or browser rendering claim' }, null, 2));
