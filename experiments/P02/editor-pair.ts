// Compile the actual pinned declarations together. This does not simulate or
// establish browser rendering, touch, holes, multipart, undo or style switching.
import type { Map } from 'maplibre-gl';
import { TerraDraw, TerraDrawPolygonMode, TerraDrawSelectMode } from 'terra-draw';
import { TerraDrawMapLibreGLAdapter } from 'terra-draw-maplibre-gl-adapter';

export function createEditorExperiment(map: Map): TerraDraw {
  return new TerraDraw({
    adapter: new TerraDrawMapLibreGLAdapter({map, coordinatePrecision: 9}),
    modes: [new TerraDrawPolygonMode(), new TerraDrawSelectMode()],
  });
}
