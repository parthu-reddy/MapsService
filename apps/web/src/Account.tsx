import {useState,type FormEvent} from 'react';
import {useSession} from './Session';
import {mapsIdentity,sessionEndpoint} from './auth-lifecycle';
export function Account(){
 const {session,message,controller}=useSession();
 const [open,setOpen]=useState(false),[phone,setPhone]=useState(''),[otp,setOTP]=useState(''),[sent,setSent]=useState(false),[busy,setBusy]=useState(false),[notice,setNotice]=useState('');
 const [choices,setChoices]=useState<{id:string;device:string;os:string;browser:string}[]>([]),[replacement,setReplacement]=useState('');
 const start=async()=>{setBusy(true);setNotice('');setOTP('');setSent(false);setChoices([]);setReplacement('');try{setOpen(await controller.beginSignIn()!==null);}catch{setNotice('Sign-in is temporarily unavailable. Try again.');}finally{setBusy(false);}};
 const submit=async(event:FormEvent)=>{event.preventDefault();if(busy)return;setBusy(true);setNotice('');try{
  const result=await controller.signInOperation(sent?'login':'otp',sent?{phone_number:phone,otp,...(replacement?{replace_session_id:replacement}:{})}:{phone_number:phone});
  if(result){setChoices(result.sessions);setNotice('Your active session limit has been reached. Choose a session to sign out before continuing.');}
  else if(!sent){setSent(true);setNotice('Enter the code sent to your phone.');}
 }catch(error){setNotice(error instanceof Error?error.message:'Sign-in is temporarily unavailable.');setOTP('');}finally{setBusy(false);}};
 if(open&&session?.authenticated)setOpen(false);
 return <div className="account" aria-label="Account">
  {session?.available&&(session.authenticated?<><span>{session.mfa?'Signed in · MFA verified':'Signed in'}</span><button onClick={()=>void controller.logout()}>Sign out</button></>:mapsIdentity?<button disabled={busy} onClick={()=>void start()}>Sign in</button>:<form method="post" action={sessionEndpoint+'login'}><button type="submit">Sign in</button></form>)}
  {open&&<form onSubmit={event=>void submit(event)} aria-label="Sign in">
   <label>Phone number<input autoFocus required inputMode="tel" autoComplete="tel-national" pattern="[0-9]{10}" maxLength={10} value={phone} disabled={sent||busy} onChange={event=>setPhone(event.target.value)}/></label>
   {sent&&<label>Verification code<input required inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={otp} disabled={busy} onChange={event=>setOTP(event.target.value)}/></label>}
   {choices.length>0&&<label>Session to sign out<select required value={replacement} disabled={busy} onChange={event=>setReplacement(event.target.value)}><option value="">Choose a session</option>{choices.map(choice=><option key={choice.id} value={choice.id}>{[choice.device,choice.os,choice.browser].filter(Boolean).join(' · ')||'Existing session'}</option>)}</select></label>}
   <button disabled={busy} type="submit">{busy?'Please wait…':sent?'Continue':'Send code'}</button>
   {sent&&<button disabled={busy} type="button" onClick={()=>{setSent(false);setOTP('');setChoices([]);setReplacement('');}}>Request a new code</button>}
   <button disabled={busy} type="button" onClick={()=>{setOpen(false);setOTP('');setChoices([]);setReplacement('');controller.cancelSignIn();}}>Cancel</button>
  </form>}
  {notice&&<p role="status">{notice}</p>}
  {message&&<div className="account-notice"><span role="status">{message}</span><button onClick={()=>void controller.refresh()}>Check account</button>{mapsIdentity&&!session?.authenticated&&<button onClick={()=>void controller.logout()}>Retry sign out</button>}</div>}
 </div>;
}
