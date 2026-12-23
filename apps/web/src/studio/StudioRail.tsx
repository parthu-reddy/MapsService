import {useRef,useState} from 'react';
import {ChartNoAxesCombined,GitCompare,Pentagon,Route,X} from 'lucide-react';
import {Surface} from '@labouffe/ui';
import {railStep,type Tool,type ToolID} from './tools';
import './studio-mode.css';

const ICONS={areas:Pentagon,roads:Route,compare:GitCompare,analyses:ChartNoAxesCombined};

/** The floating tool rail: one tab stop, the arrow keys walk it. Upright beside the card on a desktop, a bar above the
 * sheet on a phone, where each name is only read out. */
export function StudioRail({tools,chosen,choose,close,wide}:{tools:readonly Tool[];chosen:ToolID;choose:(tool:ToolID)=>void;close:()=>void;wide:boolean}){
 const buttons=useRef<(HTMLButtonElement|null)[]>([]);
 const [focused,setFocused]=useState<number|null>(null);
 const items=[...tools.map(tool=>({label:tool.label,Icon:ICONS[tool.id],pressed:tool.id===chosen,run:()=>choose(tool.id)})),{label:'Close Studio',Icon:X,pressed:undefined,run:close}];
 const stop=focused??Math.max(0,tools.findIndex(tool=>tool.id===chosen));
 return <Surface as="section" variant="glass-float" radius="lg" elevation={2} className="studio-rail" role="toolbar" aria-label="Studio tools" aria-orientation={wide?'vertical':'horizontal'}
  onBlur={event=>{if(!event.currentTarget.contains(event.relatedTarget))setFocused(null);}}>
  {items.map(({label,Icon,pressed,run},at)=><button key={label} type="button" ref={node=>{buttons.current[at]=node;}} title={label} aria-pressed={pressed} tabIndex={at===stop?0:-1} onClick={run} onFocus={()=>setFocused(at)}
   onKeyDown={event=>{const next=railStep(event.key,at,items.length,wide);if(next===null)return;event.preventDefault();buttons.current[next]?.focus();}}>
   <Icon size={20} aria-hidden="true"/><span>{label}</span></button>)}
 </Surface>;
}
