import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { gunzipSync } from 'node:zlib';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader } from 'pbf';

const bytes = readFileSync(process.argv[2]);
const tile = new VectorTile(new PbfReader(bytes[0] === 0x1f && bytes[1] === 0x8b ? gunzipSync(bytes) : bytes));
const expected = {
  roads: {type: 2, names: new Map([
    ['road-101', 'Low Corridor'], ['road-102', 'High Corridor'],
    ['road-103', 'Disconnected Parallel'], ['road-104', 'Disconnected Flyover'],
  ])},
  water: {type: 3, names: new Map([['water-201', 'Fixture Lake']])},
  buildings: {type: 3, names: new Map([['building-202', 'Fixture Building']])},
  labels: {type: 1, names: new Map([['label-40', 'ಪರೀಕ್ಷೆ / परीक्षण']])},
};
assert.deepEqual(Object.keys(tile.layers).sort(), Object.keys(expected).sort());
const observed = {};
for (const [name, oracle] of Object.entries(expected)) {
  const layer = tile.layers[name];
  assert.equal(layer.version, 2);
  assert.equal(layer.length, oracle.names.size);
  observed[name] = [];
  for (let i = 0; i < layer.length; i++) {
    const feature = layer.feature(i);
    assert.equal(feature.type, oracle.type);
    assert.equal(feature.properties.name, oracle.names.get(feature.properties.fixture_id));
    assert.ok(oracle.names.delete(feature.properties.fixture_id), 'Unexpected or duplicated fixture ID');
    assert.ok(feature.loadGeometry().every(part => part.length > 0));
    const geojson = feature.toGeoJSON(11723, 7596, 14);
    if (name === 'labels') {
      assert.ok(Math.abs(geojson.geometry.coordinates[0] - 77.6005) < 0.00001);
      assert.ok(Math.abs(geojson.geometry.coordinates[1] - 12.9735) < 0.00001);
    }
    observed[name].push({id: feature.id, type: feature.type, properties: feature.properties, geometry: geojson.geometry});
  }
  assert.equal(oracle.names.size, 0);
}
console.log(JSON.stringify({outcome: 'passed', decoder: '@mapbox/vector-tile@3.0.0 / pbf@5.1.2',
  layers: observed, scope: 'Actual Planetiler archive served through Martin; browser rendering unverified'}, null, 2));
