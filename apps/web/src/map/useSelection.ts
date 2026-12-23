import {useRef,useState} from 'react';
import type {Map as MapGL} from 'maplibre-gl';
import type {PublicSelection} from './model';
import {firstSelection,HIGHLIGHT,restoredSelection,SELECTABLE_LAYERS,visibleSelections,type Selection} from './selection';

const ATTRIBUTES='Display attributes from the pinned public tile release.';
/** The selected map feature and the public references a link carries. The functions the map's events call read refs only,
 * because the map keeps the ones it was built with. */
export function useSelection(start:PublicSelection|undefined,isCountry:boolean){
 const [pin,setPin]=useState<PublicSelection['pin']>(start?.pin),[search,setSearch]=useState<PublicSelection['search']>(start?.search),[tile,setTile]=useState<PublicSelection['tile']>(start?.tile);
 const wanted=useRef(tile);wanted.current=tile;
 const [selection,setSelection]=useState<Selection|null>(null),[message,setMessage]=useState('Select a road or place on the map.');
 const [visible,setVisible]=useState<Selection[]>([]);
 const release=useRef(''),restored=useRef(false);
 function choose(found:Selection){setSelection(found);setTile({id:found.ref,release:found.release});setMessage(ATTRIBUTES);}
 return {
  references:{pin,search,tile} as PublicSelection,setPin,setSearch,selection,message,visible,release,choose,
  forgetReferences(){setPin(undefined);setSearch(undefined);setTile(undefined);},
  /** A search result was chosen: no map feature is selected any more, and none is left to restore. */
  unchoose(){wanted.current=undefined;setTile(undefined);setSelection(null);},
  /** A new map is being built: its first idle may restore the remembered feature once. */
  mapReplaced(){restored.current=false;setSelection(null);setVisible([]);},
  filtersChanged(first:boolean){
   if(first)return;
   wanted.current=undefined;setTile(undefined);
   setVisible([]);setSelection(null);setMessage('Filters changed. Select a visible feature.');
  },
  /** The visitor moved the map. What is selected stays selected; the list described the old view. A move before the first
   * idle means the visitor has gone elsewhere, so the remembered feature is no longer looked for. */
  moved(){
   if(!restored.current){restored.current=true;wanted.current=undefined;setTile(undefined);}
   setVisible([]);
  },
  // Rehydrate at most once for this map instance.
  restore(map:MapGL){
   if(restored.current)return;restored.current=true;
   const ref=wanted.current;if(!ref)return;
   const hit=restoredSelection(()=>map.queryRenderedFeatures(),ref,release.current);
   if(hit){setSelection(hit);setMessage('Public tile selection restored from the pinned release.');}
   else{setTile(undefined);setMessage('The selected tile feature is unavailable in this view or release. Select it again.');}
  },
  notReady(){setMessage('The view is updating. Select a feature when it is ready.');},
  /** Returns whether there was a feature to select. */
  press(map:MapGL,point:{x:number;y:number}):boolean{
   const layers=map.getStyle().layers.filter(layer=>!layer.id.startsWith(HIGHLIGHT)&&'source-layer' in layer&&SELECTABLE_LAYERS.includes(String(layer['source-layer']))).map(layer=>layer.id);
   const hit=firstSelection(map.queryRenderedFeatures([[point.x-4,point.y-4],[point.x+4,point.y+4]],{layers}),release.current);
   // A line or an area has no point of its own, so the tapped spot serves.
   if(hit){if(!hit.at){const at=map.unproject([point.x,point.y]).wrap();hit.at=[at.lng,at.lat];}choose(hit);}
   else{setTile(undefined);setSelection(null);setMessage('No public feature at this point in this release.');}
   return !!hit;
  },
  browse(map:MapGL){const {items,message:found}=visibleSelections(map.queryRenderedFeatures(),release.current,isCountry);setVisible(items);setMessage(found);},
 };
}
