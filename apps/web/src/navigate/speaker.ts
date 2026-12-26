import {COPY} from '../shell/copy';
import {lasts} from './cues';

/** `blocked` is a browser that wants another press first, and `none` a phone without a voice for the page's language. */
export type VoiceState='on'|'muted'|'blocked'|'none';
const STORED='maps.trip-voice.v1';
/** How long (ms) the list of voices may take, and how long a sentence may take to begin before the browser counts as silent. */
const LIST_MS=3000,BEGIN_MS=4000;
const muted=()=>{try{return localStorage.getItem(STORED)==='off';}catch{return false;}};
function keep(on:boolean){try{if(on)localStorage.removeItem(STORED);else localStorage.setItem(STORED,'off');}catch{/* storage disabled: on again at the next trip */}}
const language=(voice:SpeechSynthesisVoice)=>voice.lang.replace('_','-').toLowerCase();
/** A voice of the phone itself, in English as spoken in India where there is one. Never one that the browser says is on a server. */
export function pickVoice(voices:readonly SpeechSynthesisVoice[]):SpeechSynthesisVoice|null{
 const own=voices.filter(voice=>voice.localService&&/^en(-|$)/.test(language(voice)));
 return own.find(voice=>language(voice)==='en-in')??own.find(voice=>voice.default)??own[0]??null;
}
export type Speaker=ReturnType<typeof speaker>;
/** The browser's voice for one page. Only `begin` and `toggle` belong in a press: an iPhone speaks only after one. */
export function speaker(changed:(state:VoiceState)=>void){
 const synth:SpeechSynthesis|undefined=window.speechSynthesis;
 let state:VoiceState=muted()?'muted':'on',present:{said:SpeechSynthesisUtterance;until:number;timer:ReturnType<typeof setTimeout>}|null=null,count=0,list:ReturnType<typeof setTimeout>|undefined;
 const set=(next:VoiceState)=>{if(next!==state){state=next;changed(state);}};
 const voice=()=>synth?pickVoice(synth.getVoices()):null;
 function over(said:SpeechSynthesisUtterance){if(present?.said!==said)return false;clearTimeout(present.timer);present=null;return true;}
 function stop(){
  if(present){clearTimeout(present.timer);present=null;}
  // Also what the browser kept from before the page was hidden.
  if(synth&&(synth.speaking||synth.pending))synth.cancel();
 }
 function utter(text:string,by:SpeechSynthesisVoice|null){
  stop();
  const said=new SpeechSynthesisUtterance(text);if(by){said.voice=by;said.lang=by.lang;}
  // A browser may drop a sentence without a word about it. Then the visitor is asked for a press.
  const timer=setTimeout(()=>{if(over(said)){synth!.cancel();set('blocked');}},BEGIN_MS);
  present={said,until:Date.now()+BEGIN_MS+2000*lasts(text),timer};
  said.onstart=()=>{if(present?.said===said){clearTimeout(timer);present.until=Date.now()+2000*lasts(text);}};
  said.onend=()=>{over(said);};
  said.onerror=event=>{if(over(said)&&event.error==='not-allowed')set('blocked');};
  synth!.speak(said);
 }
 /** In a press. Without a voice yet, an empty sentence opens the way: it holds no text that another service could read. */
 function unlock(text:string){
  if(!synth){set('none');return;}
  set('on');clearTimeout(list);
  const by=voice();if(by){utter(text,by);return;}
  synth.speak(new SpeechSynthesisUtterance(''));
  list=setTimeout(()=>{if(state==='on'&&!voice())set('none');},LIST_MS);
 }
 return {
  state:()=>state,count:()=>count,
  speaking:()=>!!present&&Date.now()<present.until,
  /** The press on Start. */
  begin(){count=0;state=muted()?'muted':'on';changed(state);if(state==='on')unlock(COPY.trip.starting);},
  /** Says a sentence instead of whatever is being said. */
  say(text:string){const by=state==='on'?voice():null;if(by){count++;utter(text,by);}},
  stop(){clearTimeout(list);stop();},
  /** The press on the voice button: off, or on again with a word to hear. */
  toggle(){
   if(state==='on'){keep(false);stop();set('muted');return;}
   keep(true);unlock(COPY.trip.voiceOn);
  },
 };
}
