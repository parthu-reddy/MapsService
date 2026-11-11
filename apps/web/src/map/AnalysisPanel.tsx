import {useEffect,useRef,useState} from 'react';
import type {Map as MapGL,GeoJSONSource} from 'maplibre-gl';
import {ANALYSES,analysisNames,analysisBudgets,analysisCapabilities,analysisInput,analysisResult,analysisFetch,type AnalysisKind,type AnalysisCaps,type AnalysisView,type AnalysisOptions,type RouteSelection} from './analyses';
const initial:AnalysisOptions={metric:'time_s',cutoffs:'60,120',policy:'fixed_start_fixed_end',spacing:'500',unit:'m'};
export function AnalysisPanel({selection,map}:{selection:RouteSelection|null;map:MapGL|null}){
 const [kind,setKind]=useState<AnalysisKind>('matrix'),[options,setOptions]=useState(initial),[caps,setCaps]=useState<AnalysisCaps|null>(null),[view,setView]=useState<AnalysisView|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState('Calculate directions, then check analysis availability.');
 const [mapVisible,setMapVisible]=useState(false);
 const epoch=useRef(0),abort=useRef<AbortController|null>(null),timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined);
 function clear(text='Analysis input changed. Calculate again.') {epoch.current++;abort.current?.abort();clearTimeout(timer.current);setBusy(false);setView(null);setMessage(text);}
 function begin(text:string,budget:number){clear(text);const token=++epoch.current,controller=new AbortController();abort.current=controller;setBusy(true);timer.current=setTimeout(()=>{if(epoch.current===token)clear('The analysis reached its time limit. Try a smaller input.');},budget);return {token,signal:controller.signal};}
 async function availability(){const {token,signal}=begin('Checking analysis availability…',5000);setCaps(null);try{const c=analysisCapabilities(await analysisFetch('analyses/capabilities',signal));if(epoch.current!==token)return;setCaps(c);setMessage('Analysis availability checked. These features use synthetic routing data and static costs.');}catch{if(epoch.current===token)setMessage('Analysis availability could not be verified. Try again.');}finally{if(epoch.current===token){clearTimeout(timer.current);setBusy(false);}}}
 async function calculate(){let q:Record<string,unknown>;try{if(!caps)throw Error('Check analysis availability first.');q=analysisInput(kind,selection,caps,options);}catch(e){clear(e instanceof Error?e.message:'Check the analysis input.');return;}
  const {token,signal}=begin('Calculating '+analysisNames[kind].toLowerCase()+'…',analysisBudgets[kind]),started=performance.now(),requestId=crypto.randomUUID();
  try{const result=analysisResult(kind,await analysisFetch(kind,signal,q),q);if(epoch.current!==token)return;setView(result);setMessage(result.summary);}catch(e){console.info(JSON.stringify({operation:'routing_analysis',stage:kind,request_id:requestId,elapsed_ms:Math.round(performance.now()-started),error_kind:signal.aborted?'cancelled':'analysis_rejected'}));if(epoch.current===token)setMessage(e instanceof Error?e.message:'The analysis could not be completed.');}finally{if(epoch.current===token){clearTimeout(timer.current);setBusy(false);}}
 }
 useEffect(()=>{clear('Directions changed. Analyses reuse the current stops and selected path.');setCaps(null);},[selection?.set.id,selection?.alternative]);
 useEffect(()=>()=>{epoch.current++;abort.current?.abort();clearTimeout(timer.current);},[]);
 useEffect(()=>{
  setMapVisible(false);
  if(!map||(!view?.contours&&!view?.line))return;
  let disposed=false;
  const source='bounded-analysis-result',fill=source+'-fill',line=source+'-line';
  const data:GeoJSON.FeatureCollection={type:'FeatureCollection',features:view?.contours??(view?.line?[{type:'Feature',properties:{},geometry:{type:'LineString',coordinates:view.line}}]:[])};
  const draw=()=>{if(!map.isStyleLoaded())return;try{const existing=map.getSource(source) as GeoJSONSource|undefined;if(existing)existing.setData(data);else map.addSource(source,{type:'geojson',data});if(!map.getLayer(fill))map.addLayer({id:fill,type:'fill',source,filter:['==',['geometry-type'],'Polygon'],paint:{'fill-color':'#8054c7','fill-opacity':.15}});if(!map.getLayer(line))map.addLayer({id:line,type:'line',source,paint:{'line-color':'#8054c7','line-width':4}});}catch{setMessage('The analysis is ready, but its map overlay could not be drawn.');}};
  const rendered=()=>{if(!disposed&&map.getLayer(line)&&map.getSource(source)&&map.isSourceLoaded(source))setMapVisible(true);};
  map.on('idle',rendered);draw();map.on('styledata',draw);
  return ()=>{disposed=true;map.off('idle',rendered);map.off('styledata',draw);for(const id of [line,fill])if(map.getLayer(id))map.removeLayer(id);if(map.getSource(source))map.removeSource(source);};
 },[map,view]);
 function edit(patch:Partial<AnalysisOptions>){clear();setOptions(old=>({...old,...patch}));}
 return <details className="analysis-panel"><summary>Routing analyses</summary>
  <p>Uses the stops, travel options and selected path from Directions. No fleet optimisation, live traffic or transit. Contours and trace matches are approximate.</p>
  <button type="button" onClick={()=>void availability()} disabled={busy}>Check analysis availability</button>
  <label>Routing analysis <select aria-label="Routing analysis" value={kind} onChange={e=>{clear();setKind(e.target.value as AnalysisKind);}}>{ANALYSES.map(name=><option key={name} value={name}>{analysisNames[name]}</option>)}</select></label>
  {caps&&<p aria-label="Selected analysis availability">{caps.features[kind].available?'Available with synthetic data.':'Unavailable: '+caps.features[kind].reason.replaceAll('_',' ').toLowerCase()+'.'}</p>}
  {kind==='optimise'&&<label>Endpoint policy <select aria-label="Endpoint policy" value={options.policy} onChange={e=>edit({policy:e.target.value as AnalysisOptions['policy']})}><option value="fixed_start_fixed_end">Keep first and last stops</option><option value="fixed_start_roundtrip">Return to the first stop</option></select></label>}
  {kind==='isochrones'&&<><label>Contour metric <select aria-label="Contour metric" value={options.metric} onChange={e=>edit({metric:e.target.value as AnalysisOptions['metric']})}><option value="time_s">Time in seconds</option><option value="distance_m">Distance in metres</option></select></label><label>Contour cutoffs <input aria-label="Contour cutoffs" value={options.cutoffs} onChange={e=>edit({cutoffs:e.target.value})}/></label><p>1–4 increasing comma-separated cutoffs. Maximum 3600 seconds or 20000 metres; starts at the first stop.</p></>}
  {kind==='match'&&<p>Matches the selected path coordinates as an ordered trace. The result is not a road identity or proof of survey accuracy.</p>}
  {kind==='elevation'&&<><label>Sample spacing in metres <input aria-label="Sample spacing in metres" type="number" min={Math.max(10,caps?.elevation_dem?.resolution_m??10)} max="10000" value={options.spacing} onChange={e=>edit({spacing:e.target.value})}/></label><label>Height unit <select aria-label="Height unit" value={options.unit} onChange={e=>edit({unit:e.target.value as 'm'|'ft'})}><option value="m">Metres</option><option value="ft">Feet</option></select></label>{caps?.elevation_dem&&<p aria-label="Route elevation source">Synthetic {caps.elevation_dem.source}; {caps.elevation_dem.date}; {caps.elevation_dem.resolution_m} m resolution; datum {caps.elevation_dem.vertical_datum}. Nearest grid cell, no interpolation. Separate from the terrain display.</p>}</>}
  <p>Matrix: up to 25×25 stops. Stop ordering: 2–10 occurrences. Trace: up to 5000 points. Elevation: at most 100 km and 5000 samples. One request at a time per feature; no queue.</p>
  <button type="button" onClick={()=>void calculate()} disabled={busy||!selection?.request||!caps?.features[kind].available}>Run analysis</button>
  <button type="button" onClick={()=>clear('Analysis cancelled.')} disabled={!busy}>Cancel analysis</button>
  <p role="status" aria-label="Routing analysis status">{message}</p>
  {view&&<section aria-label="Analysis results">
   {view.matrix&&<table><caption>Directed distance and time matrix</caption><thead><tr><th>From / to</th>{view.matrix[0].map((_,j)=><th key={j}>Stop {j+1}</th>)}</tr></thead><tbody>{view.matrix.map((row,i)=><tr key={i}><th>Stop {i+1}</th>{row.map((c,j)=><td key={j}>{c.distance_m===null?'Unknown: '+c.status.replaceAll('_',' ').toLowerCase():`${Math.round(c.distance_m)} m / ${Math.round(c.duration_s!)} s`}</td>)}</tr>)}</tbody></table>}
   {view.order&&<p aria-label="Ordered stop occurrences">{view.order.join(' → ')}</p>}
   {(view.contours||view.line)&&<p role="status" aria-label="Analysis map display">{mapVisible?(view.contours?'Contours are shown in purple on the map.':'The matched path is shown in purple on the map.'):'Drawing analysis on the map…'}</p>}
   {view.samples&&<><table><caption>Elevation samples ({view.unit})</caption><thead><tr><th>Distance along path (m)</th><th>Height ({view.unit})</th><th>Sample state</th></tr></thead><tbody>{view.samples.map((s,i)=><tr key={i}><td>{Math.round(s.chainage_m)}</td><td>{s.elevation===null?'Unknown':s.elevation.toFixed(1)}</td><td>{s.status.replaceAll('_',' ')}</td></tr>)}</tbody></table><p>{view.summary}</p></>}
  </section>}
 </details>;
}
