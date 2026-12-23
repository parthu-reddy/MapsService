import {useEffect} from 'react';
import {Map as MapGL} from 'maplibre-gl';
export function useMapInstance(container:HTMLElement,scope:string,theme:string){
 useEffect(()=>{const map=new MapGL({container,style:theme});return()=>map.remove();},[container,scope]);
}
