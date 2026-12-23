import {useRef,type ReactNode} from 'react';
import type {studioAccess,Tool,ToolID} from './tools';

/** What the sheet shows in Studio. A tool's panel stays mounted once shown, hidden while another is chosen, so no
 * half-finished work is lost. `kept` names the panels mounted as soon as anyone signs in, which restore what this tab
 * was showing. */
export function StudioLevel({access,shown,tools,chosen,panels,kept,onAccount}:{access:ReturnType<typeof studioAccess>;shown:boolean;tools:readonly Tool[];chosen:ToolID;
 panels:Partial<Record<ToolID,ReactNode>>;kept:boolean;onAccount:()=>void}){
 const mounted=useRef(new Set<ToolID>());
 if(kept){mounted.current.add('areas');mounted.current.add('roads');}
 if(shown&&tools.some(tool=>tool.id===chosen))mounted.current.add(chosen);
 return <>
  {access==='checking'&&<p>Checking your account…</p>}
  {access==='out'&&<><p>Sign in to use Studio.</p><button onClick={onAccount}>Open account</button></>}
  {(Object.keys(panels) as ToolID[]).map(id=>mounted.current.has(id)&&<div key={id} className="studio-tool" hidden={access!=='in'||id!==chosen}>{panels[id]}</div>)}
 </>;
}
