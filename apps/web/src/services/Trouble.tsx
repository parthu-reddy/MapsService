import {AlertBanner,Button} from '@labouffe/ui';
import {COPY,LABEL} from '../shell/copy';

/** A provider who has left since, and the way to others. */
export function Gone({onOthers}:{onOthers:()=>void}){return <><Trouble words={COPY.services.gone}/><Button onClick={onOthers}>{LABEL.lookForOthers}</Button></>;}
/** What went wrong and the way on. */
export function Trouble({words,again}:{words:string;again?:()=>void}){
 return <div role="alert" className="service-trouble"><AlertBanner variant="error">{words}</AlertBanner>{again&&<Button variant="outline" onClick={again}>{LABEL.tryAgain}</Button>}</div>;
}
