// Experimental composition around the existing drawing library, not a GIS
// editor implementation. Every original ring keeps an explicit role and ID.
// Actual interaction, topology validation and deliberate add/remove operations
// remain required before this can become the application editor adapter.
import type {Feature, Polygon, MultiPolygon, Position} from 'geojson';

type AreaFeature = Feature<Polygon | MultiPolygon>;
type RingBinding = {id: string; partId: string; partIndex: number; ringIndex: number; role: 'outer'|'hole'};
type EditorRingFeature = Feature<Polygon,{mode:string;partId:string;ringRole:'outer'|'hole'}>;
export type RingDraft = {original: AreaFeature; bindings: RingBinding[]; editorFeatures: EditorRingFeature[]};

function ringCoordinates(value: unknown): Position[] {
  if (!Array.isArray(value) || value.length < 4) throw new Error('Ring needs at least four closed coordinates');
  for (const point of value) {
    if (!Array.isArray(point) || point.length !== 2 ||
        !point.every(v => typeof v === 'number' && Number.isFinite(v)) ||
        Math.abs(point[0]) > 180 || Math.abs(point[1]) > 90) throw new Error('Invalid 2D geographic coordinate');
  }
  const first = value[0], last = value[value.length-1];
  if (first[0] !== last[0] || first[1] !== last[1]) throw new Error('Ring is not closed');
  return structuredClone(value);
}

export function splitForEditor(feature: AreaFeature): RingDraft {
  if (feature.type !== 'Feature' || !feature.geometry ||
      !['Polygon','MultiPolygon'].includes(feature.geometry.type)) throw new Error('Expected polygonal feature');
  const original = structuredClone(feature);
  const parts = feature.geometry.type === 'Polygon' ? [feature.geometry.coordinates] : feature.geometry.coordinates;
  if (!Array.isArray(parts) || parts.length === 0) throw new Error('Area has no components');
  const bindings: RingBinding[] = [], editorFeatures: EditorRingFeature[] = [];
  for (const [partIndex, part] of parts.entries()) {
    if (!Array.isArray(part) || part.length === 0) throw new Error('Component has no outer ring');
    const partId = crypto.randomUUID();
    for (const [ringIndex, ring] of part.entries()) {
      const id = crypto.randomUUID(), role = ringIndex === 0 ? 'outer' : 'hole';
      bindings.push({id, partId, partIndex, ringIndex, role});
      editorFeatures.push({type:'Feature', id, properties:{mode:'polygon', partId, ringRole:role},
        geometry:{type:'Polygon', coordinates:[ringCoordinates(ring)]}});
    }
  }
  return {original, bindings, editorFeatures};
}

export function composeAfterEdit(draft: RingDraft, features: Feature<Polygon>[]): AreaFeature {
  if (features.length !== draft.bindings.length) throw new Error('Missing/added ring requires an explicit structural operation');
  const byId = new Map<string,Feature<Polygon>>();
  for (const feature of features) {
    if (typeof feature.id !== 'string' || byId.has(feature.id)) throw new Error('Missing or duplicate ring identity');
    byId.set(feature.id,feature);
  }
  const parts: Position[][][] = [];
  for (const binding of draft.bindings) {
    const feature = byId.get(binding.id);
    if (!feature || feature.geometry.type !== 'Polygon' || feature.geometry.coordinates.length !== 1) throw new Error('Unknown/missing ring or unsupported editor geometry');
    // Role/part identity comes from the revision binding, never a mutable editor
    // property or returned feature order. An edited hole cannot become an outer.
    const part = parts[binding.partIndex] ??= [];
    if (part[binding.ringIndex]) throw new Error('Duplicate canonical ring slot');
    part[binding.ringIndex] = ringCoordinates(feature.geometry.coordinates[0]);
  }
  const result = structuredClone(draft.original);
  result.geometry = draft.original.geometry.type === 'Polygon' ?
    {type:'Polygon',coordinates:parts[0]} : {type:'MultiPolygon',coordinates:parts};
  return result;
}
