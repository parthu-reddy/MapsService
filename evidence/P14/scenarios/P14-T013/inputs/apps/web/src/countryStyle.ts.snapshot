import type {LayerSpecification, StyleSpecification} from 'maplibre-gl';

// The shared bundle's styles belong to synthetic fixtures. Reuse its licensed
// assets, then explicitly adapt display and attribution for the dated OSM map.
export function countryStyle(input: StyleSpecification): StyleSpecification {
 const style=structuredClone(input),source=style.sources.basemap,dark=input.name?.toLowerCase().includes('dark');
 if(!source||source.type!=='vector')throw Error('Invalid local basemap style.');
 source.attribution='© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a> · ODbL · Local preview';
 style.name='India local basemap';style.metadata={schema_id:'maps-basemap-v1',synthetic:false,scope:'local_country_basemap_preview'};
 const layers:LayerSpecification[]=[];
 for(const layer of style.layers){
  if(layer.id==='roads'){
   for(const [id,minzoom,width,classes] of [
    ['major',5,4,['motorway','trunk']],['primary',7,3,['primary','motorway_link','trunk_link','primary_link']],
    ['secondary',9,2.5,['secondary','secondary_link']],['tertiary',10,2,['tertiary','tertiary_link']],
    ['local',12,1.1,['residential','unclassified','service','living_street']],['paths',14,.6,['path','track','footway','cycleway','pedestrian']]
   ] as const){
    layers.push({...structuredClone(layer),id:'roads-'+id,minzoom,filter:['in',['get','class'],['literal',[...classes]]],paint:{'line-color':id==='local'||id==='paths'?(dark?'#77818c':'#ffffff'):(dark?'#c9a265':'#e0bc79'),'line-width':['interpolate',['linear'],['zoom'],5,.4,14,width,22,width*4]}} as LayerSpecification);
   }
  }else if(layer.id==='boundaries'){
   for(const [id,minzoom,levels] of [['country',4,['2']],['state',5,['3','4']],['district',8,['5','6']],['local',11,['7','8','9','10']]] as const){
    layers.push({...structuredClone(layer),id:'boundaries-'+id,minzoom,filter:['all',['==',['get','class'],'administrative'],['in',['get','admin_level'],['literal',[...levels]]]]} as LayerSpecification);
   }
  }else if(layer.id==='place-labels'&&layer.type==='symbol'){
   layers.push({...layer,layout:{...layer.layout,'text-field':['coalesce',['get','name:en'],['get','name'],''],'text-size':13,'text-offset':[0,0]}});
  }else if(layer.id==='road-labels'&&layer.type==='symbol'){
   layers.push({...layer,minzoom:14,layout:{...layer.layout,'text-size':12,'symbol-spacing':400}});
  }else if(layer.id==='pois'&&layer.type==='symbol'){
   layers.push({...layer,minzoom:15,filter:['any',['has','name'],['has','name:en']],layout:{...layer.layout,'text-field':['coalesce',['get','name:en'],['get','name'],''],'text-size':12,'icon-size':.65}});
  }else if(layer.id==='buildings'&&layer.type==='fill'){
   layers.push({...layer,paint:{'fill-color':dark?'#49515b':'#dfd6c8','fill-outline-color':dark?'#64717b':'#c9bead'}});
  }else layers.push(layer);
 }
 style.layers=layers;return style;
}
