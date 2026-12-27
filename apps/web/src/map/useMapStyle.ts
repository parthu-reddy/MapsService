import {useEffect,useRef,useState,type RefObject} from 'react';
import type {FilterSpecification,Map as MapGL} from 'maplibre-gl';
import {applyFilters,listedStates,stateBoundary,type StateBoundary} from './filters';
import type {Filters} from './model';
import {keepChoice,PREFERS_DARK,shownStyle,type StyleChoice} from './theme';
import {useMediaQuery} from '../shell/useMediaQuery';

/** What the visitor chose to see: the theme, the layer filters and the state boundary. */
export function useMapStyle({map,start,onFilters}:{map:RefObject<MapGL|null>;start:{choice:StyleChoice;filters:Filters};onFilters:(first:boolean)=>void}){
 // Resolved on the first render, so the first map is built in its style; under Auto it then follows the system.
 const [choice,setChoice]=useState(start.choice),theme=shownStyle(choice,useMediaQuery(PREFERS_DARK));
 const [filters,setFilters]=useState<Filters>(start.filters);
 const [states,setStates]=useState<StateBoundary[]>([]),[stateFilter,setStateFilter]=useState('');
 const styled=useRef<MapGL|null>(null),originals=useRef(new Map<string,FilterSpecification|undefined>()),first=useRef(true);
 const chosen=useRef({filters,stateFilter});chosen.current={filters,stateFilter};
 const apply=(m:MapGL)=>applyFilters(m,chosen.current.filters,chosen.current.stateFilter,originals.current);
 // isStyleLoaded() stays false until every tile has arrived, so it would drop a filter changed while the map loads.
 useEffect(()=>{const m=map.current;if(m&&styled.current===m)apply(m);
  onFilters(first.current);first.current=false;
 // A choice of places hides nothing that this selection holds; its owner decides what stays chosen.
 },[filters.roads,filters.highways,stateFilter]);
 return {theme,choice,chooseStyle(next:StyleChoice){keepChoice(next);setChoice(next);},filters,setFilters,states,stateFilter,setStateFilter,styled,
  forgetStates(){setStateFilter('');setStates([]);},
  /** The next style brings its own filters. */
  styleReplaced(){originals.current.clear();},
  styleLoaded(m:MapGL){styled.current=m;apply(m);},
  readStates(m:MapGL){
   const found=m.querySourceFeatures('basemap',{sourceLayer:'boundaries',filter:stateBoundary});
   setStates(previous=>listedStates(found,previous,chosen.current.stateFilter));
  }};
}
