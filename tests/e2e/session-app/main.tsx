import {useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import {SessionProvider,useSession} from '../../../apps/web/src/Session';
import {Account} from '../../../apps/web/src/Account';
const base=import.meta.env.BASE_URL;
function Fixture(){
 const {session,controller}=useSession();
 const [preview,setPreview]=useState<string|null>(null);
 const [draft,setDraft]=useState<{subject:string;text:string}|null>(null);
 const [operator,setOperator]=useState('');
 const [publicState,setPublic]=useState('');
 const subject=session?.authenticated?session.subject:null;
 async function read(path:string,signal:AbortSignal){const r=await fetch(base+path,{credentials:'same-origin',cache:'no-store',signal});if(!r.ok)throw Error('Access unavailable');return r;}
 useEffect(()=>{
  if(!subject)return;
  return controller.register({validate:async(signal)=>{await Promise.all(['','/export','/history','/tiles/0/0/0.mvt'].map(suffix=>read('api/v1/resources/'+subject+suffix,signal)));},clear:()=>setPreview(null)});
 },[subject,controller]);
 async function load(){
  if(!subject)return;
  try{const value=await controller.privateRead(async(signal)=>{
   // Exercise real private document, export, history, MVT and search delivery.
   const paths=['api/v1/resources/'+subject,'api/v1/resources/'+subject+'/export','api/v1/resources/'+subject+'/history','api/v1/resources/'+subject+'/tiles/0/0/0.mvt','api/v1/search/resources?q=Session'];
   const values=await Promise.all(paths.map(async path=>{const r=await read(path,signal);return path.includes('.mvt')?'Private tile '+(await r.arrayBuffer()).byteLength+' bytes':await r.text();}));return values.join('\n');
  });setPreview(value);}catch{setPreview(null);}
 }
 async function fault(command:string){
  const r=await fetch(base+'api/v1/fixture/'+command,{method:'POST',credentials:'same-origin'});setOperator(r.status===204?'Applied '+command:'Fixture control unavailable');
 }
 async function checkPublic(){const r=await fetch(base+'api/v1/public-fixture',{cache:'no-store'});setPublic(r.ok?await r.text():'Public unavailable');}
 return <main><h1>Session recovery exercise</h1><p>Owned synthetic fixture. Fault controls represent operator actions.</p><Account/>
 <button onClick={()=>void load()} disabled={!subject}>Load private preview</button>
 {preview&&<section aria-label="Private preview"><pre>{preview}</pre><label>Unsaved draft<textarea value={draft?.subject===subject?draft.text:''} onChange={e=>setDraft({subject:subject!,text:e.target.value})}/></label></section>}
 {!preview&&draft&&<p>Unsaved work is held only in this tab. While this page stays open, restore access with the same account and reopen the item to recover it. Signing in again, reloading or closing the tab discards it.</p>}
 <fieldset><legend>Fixture operator controls</legend>{['expire','break-policy','restore-policy','revoke','disable'].map(command=><button key={command} onClick={()=>void fault(command)}>{command}</button>)}<output>{operator}</output></fieldset>
 <button onClick={()=>void checkPublic()}>Check public fixture</button><output aria-label="Public fixture">{publicState}</output>
 </main>;
}
createRoot(document.getElementById('root')!).render(<SessionProvider><Fixture/></SessionProvider>);
