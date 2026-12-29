import {areaCounts,candidateText,draftText} from './studio-rules';
import {canonicalExport,documentJSON} from './model';
import './studio.css';
import {useAreaStudio,type AreaStudioProps} from './useAreaStudio';
/** The studio behind LazyAreaStudio's button: `opener` is that button and `onOverlayStatus` fills its status line. */
export function AreaStudio(props:AreaStudioProps){
 const {open}=props;
 const {dialog,element,name,message,ready,drawing,busy,result,preview,importText,exportText,setExportText,ring,part,setPart,vertex,setVertex,lon,setLon,lat,setLat,state,draft,selected,points,approximate,repairHistory,
  metadataName,metadataRaw,hasDraft,controls,
  rename,keepEscape,keepTab,dismiss,close,begin,cancel,chooseRing,selectRing,applyCoordinate,vertexEdit,removeRing,undo,redo,switchStyle,retryMap,request,cancelRequest,readImportFile,typeImport,accept,declinePreview,download}=useAreaStudio(props);
 return <>{open&&<dialog ref={dialog} className="area-studio" aria-label="Area studio" onKeyDown={keepEscape} onKeyDownCapture={keepTab} onCancel={e=>{e.preventDefault();dismiss();}}>
  <header><h2>Area studio</h2><button aria-label="Close area studio" onClick={close}>Close</button></header>
  <div className="area-layout"><aside className="area-tools" aria-label="Area tools">
   <p>Unsaved drafts stay in this tab.</p>{controls}<label>Area name<input value={name} onChange={e=>rename(e.target.value)}/></label>
   <div className="area-actions"><button disabled={!ready||drawing} onClick={()=>begin(hasDraft?'part':'new')}>{hasDraft?'Draw new part':'Draw area'}</button><button disabled={!hasDraft||!ready||drawing} onClick={()=>begin('hole')}>Draw hole</button>{drawing&&<button onClick={cancel}>Cancel drawing</button>}</div>
   <label>Part receiving hole<select aria-label="Part receiving hole" value={part} disabled={drawing||!state} onChange={e=>setPart(e.target.value)}>{state?.parts.map((p,i)=><option value={p.id} key={p.id}>Part {i+1}</option>)}</select></label>
   <fieldset disabled={!state||drawing||!selected}><legend>Edit vertices</legend><label>Area ring<select aria-label="Area ring" value={ring} onChange={e=>chooseRing(e.target.value)}>{draft?.bindings.map(b=><option value={b.id} key={b.id}>Part {b.partIndex+1} · {b.role} {b.ringIndex}</option>)}</select></label>
    <button onClick={selectRing}>Select ring on map</button><label>Area vertex<select aria-label="Area vertex" value={vertex} onChange={e=>setVertex(Number(e.target.value))}>{points.map((_,i)=><option value={i} key={i}>Vertex {i+1}</option>)}</select></label>
    <form onSubmit={applyCoordinate}><label>Area longitude<input value={lon} onChange={e=>setLon(e.target.value)} inputMode="decimal"/></label><label>Area latitude<input value={lat} onChange={e=>setLat(e.target.value)} inputMode="decimal"/></label><button>Apply area coordinate</button></form>
    <div className="area-actions"><button onClick={()=>vertexEdit({type:'insert-midpoint'})}>Insert vertex</button><button onClick={()=>vertexEdit({type:'remove'})}>Remove vertex</button><button onClick={removeRing}>Remove hole or part</button></div>
   </fieldset>
   <div className="area-actions"><button disabled={!hasDraft||drawing} onClick={undo}>Undo area</button><button disabled={!hasDraft||drawing} onClick={redo}>Redo area</button><button disabled={!ready} onClick={switchStyle}>Switch area style</button><button onClick={retryMap}>Retry area map</button></div>
   <p aria-label="Area counts">{areaCounts(state)}</p>
   {state&&<p aria-label="Approximate area preview">Approximate preview: {approximate===null?'unavailable for this draft':approximate.toFixed(2)+' m²'}. Server validation and saved WGS84 area are final.</p>}
   <div className="area-actions"><button disabled={!hasDraft||drawing||busy} onClick={()=>void request('validate')}>Validate area</button><button disabled={!hasDraft||drawing||busy} onClick={()=>void request('repair')}>Preview repair</button>{busy&&<button onClick={cancelRequest}>Cancel area request</button>}</div>
   <p role="status" aria-label="Area status">{message}</p>
   {result?.summary&&<div aria-label="Canonical area metrics"><p>Server WGS84 area: {result.summary.area_m2} m²</p><p>Perimeter: {result.summary.perimeter_m} m</p><p>{result.summary.shape_sha256}</p><button onClick={()=>setExportText(canonicalExport(result.document,result.metadata_json))}>Export canonical area</button></div>}
   <details><summary>Import area</summary><p>Use maps-area-v1, EPSG:4326 and document fields. Imports do not assign ownership or publication.</p><label>Area import file<input type="file" accept=".json,application/json" onChange={readImportFile}/></label><label>Area import JSON<textarea aria-label="Area import JSON" value={importText} onChange={e=>typeImport(e.target.value)}/></label><button disabled={drawing||busy||!importText} onClick={()=>void request('import')}>Preview import</button></details>
   {preview&&<div className="area-preview" aria-label="Area preview"><h3>{preview.kind==='repair'?'Repair preview':'Import preview'}</h3><p>{preview.value.reason}</p><p>{candidateText(preview.value)}</p><pre>{documentJSON(preview.value.document.name,preview.value.document.geometry,preview.value.metadata_json)}</pre><button disabled={drawing} onClick={accept}>{preview.kind==='repair'?'Accept repair':'Use imported draft'}</button><button onClick={declinePreview}>Decline preview</button></div>}
   {exportText&&<div aria-label="Area export"><label>Canonical export JSON<textarea aria-label="Canonical export JSON" readOnly value={exportText}/></label><button onClick={download}>Download area JSON</button></div>}
   <details><summary>Draft geometry and repair history</summary><p>Undo and repair history are limited; older entries expire during long sessions.</p><pre aria-label="Area draft">{draftText(state,metadataName,metadataRaw)}</pre><pre aria-label="Area repair history">{JSON.stringify(repairHistory)}</pre></details>
  </aside><div className="area-map" ref={element} aria-label="Area drawing map"/></div>
 </dialog>}</>;
}
