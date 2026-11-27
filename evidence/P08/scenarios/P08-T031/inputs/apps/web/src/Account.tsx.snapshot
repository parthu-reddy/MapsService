import {useSession} from './Session';
const endpoint=import.meta.env.BASE_URL+'api/v1/auth/';
export function Account(){
 const {session,message,controller}=useSession();
 return <div className="account" aria-label="Account">
  {session?.available&&(session.authenticated?<><span>{session.mfa?'Signed in · MFA verified':'Signed in'}</span><button onClick={()=>void controller.logout()}>Sign out</button></>:<form method="post" action={endpoint+'login'}><button type="submit">Sign in</button></form>)}
  {message&&<div className="account-notice"><span role="status">{message}</span><button onClick={()=>void controller.refresh()}>Check account</button></div>}
 </div>;
}
