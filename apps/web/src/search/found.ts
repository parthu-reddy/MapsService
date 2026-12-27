import {placeHeading} from './results';
import type {Found} from './useFoundPlace';
import {LABEL} from '../shell/copy';

/** The name of a found place, once it has arrived or while only its row is known, and what kind of place it is. */
export const foundTitle=(found:Found)=>found.place?placeHeading(found.place.feature).title:found.name||LABEL.aPlace;
export const foundGroup=(found:Found|null)=>found?.kind?.group||found?.place?.feature.group||'';
