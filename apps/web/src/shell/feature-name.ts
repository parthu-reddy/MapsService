import type {Selection} from '../map/selection';
import {LABEL} from './copy';

export const featureName=(selection:Selection)=>String(selection.properties.name??LABEL.unknownName);
