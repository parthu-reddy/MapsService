import type {ReactNode} from 'react';

export const ROAD_PROMPT='Choose a road from the current catalogue. Each selection keeps its direction and exact extent.';
/** The part of the road section everyone sees; the selector itself is RoadPanel's, in its own chunk. */
export function RoadShell({open=false,disabled=true,onToggle,message=ROAD_PROMPT,children}:{open?:boolean;disabled?:boolean;onToggle?:()=>void;message?:string;children?:ReactNode}){
 return <section className="road-panel" aria-label="Road sections"><h2>Select a road section.</h2><p>Choose a road explicitly, then keep a point, a partial interval, or its whole mapped extent.</p><button aria-expanded={open} disabled={disabled} onClick={onToggle}>{open?'Close road selector':'Open road selector'}</button>
 {children}
 <p role="status" aria-label="Road selection status">{message}</p></section>;
}
