/** Which tool the next press on the map belongs to: the coordinate form, the search, or a directions stop by its index.
 * Only one can wait at a time, so it is one value. */
export type Picker=null|'coordinates'|'search'|number;
/** What a press on the map means. While the view moves, the features under the finger are not the ones on screen. */
export function pressMeaning(interactive:boolean,picker:Picker):'wait'|'coordinate'|'select'{
 return !interactive?'wait':picker==='coordinates'?'coordinate':'select';
}
