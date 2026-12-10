// Maps' side of the shared labouffe sign-in (@labouffe/ui). The package renders the screen; this drives it over
// Maps' own session protocol (SessionController: an HttpOnly cookie plus a CSRF token, through
// /api/v1/maps-session/*). It never sees a token and keeps the phone number and code only in memory while the
// sheet is open. No React here, so node --test can exercise it directly.
export type SessionLimitChoice={id:string;device:string;os:string;browser:string};
export type SignInPort={
 beginSignIn():Promise<string|null>;
 signInOperation(operation:'otp'|'login',body:Record<string,string>):Promise<{code:'SESSION_LIMIT';sessions:SessionLimitChoice[]}|null>;
 cancelSignIn():void;
};
export type SessionChoiceView={id:string;os:string;browser:string};
export type SignInState={
 open:boolean;phoneNumber:string;otpCode:string;otpSent:boolean;loading:boolean;error:string;
 showSessionModal:boolean;sessionChoices:SessionChoiceView[];
};
export const PHONE_INVALID='Enter a valid 10-digit phone number.';
export const OTP_INVALID='Enter the 6-digit code sent to your phone.';
export const UNAVAILABLE='Sign-in is temporarily unavailable. Try again.';
const CLOSED:SignInState={open:false,phoneNumber:'',otpCode:'',otpSent:false,loading:false,error:'',showSessionModal:false,sessionChoices:[]};
// The package's session row reads "{os} • {browser}"; Maps' protocol also names the device, which leads.
const choiceView=(choice:SessionLimitChoice):SessionChoiceView=>({id:choice.id,os:[choice.device,choice.os].filter(Boolean).join(' · ')||'Existing session',browser:choice.browser||''});
const message=(error:unknown)=>error instanceof Error&&error.message?error.message:UNAVAILABLE;

export class MapsSignIn{
 private state:SignInState=CLOSED;
 private listeners=new Set<()=>void>();
 // Every flow step takes a ticket; a later step (or cancel) makes an earlier step's late answer inert.
 private ticket=0;
 private readonly port:SignInPort;
 constructor(port:SignInPort){this.port=port;}
 subscribe=(listener:()=>void)=>{this.listeners.add(listener);return ()=>{this.listeners.delete(listener);};};
 getSnapshot=()=>this.state;
 private set(next:Partial<SignInState>){this.state={...this.state,...next};for(const listener of this.listeners)listener();}
 private log(stage:string,started:number,errorKind:string){
  // Fixed fields only: never the phone number, the code, a session id or the server's message.
  console.info(JSON.stringify({operation:'sign_in',stage,run_id:crypto.randomUUID(),elapsed_ms:Math.max(0,Math.round(performance.now()-started)),error_kind:errorKind}));
 }
 // Runs one protocol step. Returns undefined when it failed or was superseded.
 private async step<T>(stage:string,work:()=>Promise<T>):Promise<T|undefined>{
  const ticket=++this.ticket,started=performance.now();this.set({loading:true,error:''});
  try{const result=await work();if(ticket!==this.ticket)return undefined;this.set({loading:false});return result;}
  catch(error){if(ticket===this.ticket){this.set({loading:false,error:message(error)});this.log(stage,started,error instanceof Error&&error.message?'refused':'unavailable');}return undefined;}
 }
 // Opening asks Maps for a fresh pre-login binding. A null answer means another tab already finished signing in.
 async open(){
  this.set({...CLOSED,open:true});
  const binding=await this.step('begin',()=>this.port.beginSignIn());
  if(binding===null)this.set(CLOSED);
 }
 setPhone=(value:string)=>this.set({phoneNumber:value.replace(/\D/g,'').slice(0,10)});
 setOtpCode=(value:string)=>this.set({otpCode:value.replace(/\D/g,'').slice(0,6)});
 async sendOtp(){
  if(!/^\d{10}$/.test(this.state.phoneNumber)){this.set({error:PHONE_INVALID});return;}
  const phone=this.state.phoneNumber;
  if(await this.step('otp',()=>this.port.signInOperation('otp',{phone_number:phone}))!==undefined)this.set({otpSent:true,otpCode:''});
 }
 // Resending renews the pre-login binding first, so a binding that expired while the person waited recovers in
 // one action instead of failing on its stale CSRF token.
 async resendOtp(){
  const phone=this.state.phoneNumber;this.set({otpCode:''});
  const binding=await this.step('resend',()=>this.port.beginSignIn());
  if(binding===null){this.set(CLOSED);return;}
  if(binding!==undefined&&await this.step('otp',()=>this.port.signInOperation('otp',{phone_number:phone}))!==undefined)this.set({otpSent:true});
 }
 async verifyOtp(){
  if(!/^\d{6}$/.test(this.state.otpCode)){this.set({error:OTP_INVALID});return;}
  await this.login({});
 }
 // At the session limit the person picks the session to replace; the same code completes the sign-in.
 async replaceSession(sessionId:string){await this.login({replace_session_id:sessionId});}
 private async login(extra:Record<string,string>){
  const {phoneNumber,otpCode}=this.state;
  const result=await this.step('login',()=>this.port.signInOperation('login',{phone_number:phoneNumber,otp:otpCode,...extra}));
  if(result)this.set({showSessionModal:true,sessionChoices:result.sessions.map(choiceView)});
  // A completed login reloads the page from the controller; nothing else to do here.
 }
 setShowSessionModal=(open:boolean)=>this.set({showSessionModal:open});
 back=()=>{++this.ticket;this.set({otpSent:false,otpCode:'',error:'',loading:false,showSessionModal:false,sessionChoices:[]});};
 // Another tab completed a sign-in: close without cancelling, because there is nothing left to cancel.
 dismiss=()=>{++this.ticket;if(this.state.open)this.set(CLOSED);};
 cancel=()=>{this.dismiss();this.port.cancelSignIn();};
}
