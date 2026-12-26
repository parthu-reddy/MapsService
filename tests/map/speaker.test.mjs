// The voice of the page, on a made-up voice of the browser.
import {test,beforeEach,afterEach,mock} from 'node:test';
import assert from 'node:assert/strict';
import './drive.mjs';
const {pickVoice,speaker}=await import('../../apps/web/src/navigate/speaker.ts');
const {COPY}=await import('../../apps/web/src/shell/copy.ts');
const voice=(lang,localService=true,more={})=>({name:lang,lang,localService,default:false,...more});
let synth,states,kept;
beforeEach(()=>{
 mock.timers.enable({apis:['setTimeout','Date'],now:1000});kept=new Map();states=[];
 globalThis.localStorage={getItem:k=>kept.get(k)??null,setItem:(k,v)=>kept.set(k,String(v)),removeItem:k=>kept.delete(k)};
 globalThis.SpeechSynthesisUtterance=class{constructor(text){this.text=text;}};
 synth={voices:[voice('en-US'),voice('en-IN')],spoken:[],cancels:0,speaking:false,pending:false,getVoices(){return this.voices;},
  speak(u){this.spoken.push(u);this.speaking=true;},cancel(){this.cancels++;this.speaking=false;const u=this.spoken.at(-1);u?.onerror?.({error:'canceled'});}};
 globalThis.window={speechSynthesis:synth};
});
afterEach(()=>mock.timers.reset());
const make=()=>speaker(state=>states.push(state)),begun=u=>u.onstart?.(),done=u=>{synth.speaking=false;u.onend?.();};

test('only a voice on the phone is used, first the one for India',()=>{
 const [us,india,hindi,far]=[voice('en-US'),voice('en_IN'),voice('hi-IN'),voice('en-IN',false)];
 assert.equal(pickVoice([us,india]),india);assert.equal(pickVoice([far,us]),us);assert.equal(pickVoice([us,voice('en-GB',true,{default:true})]).lang,'en-GB');
 for(const none of [[],[far],[hindi],[far,hindi]])assert.equal(pickVoice(none),null);
});
test('the first words are spoken in the press on Start itself, by that voice',()=>{
 const out=make();out.begin();assert.deepEqual(synth.spoken.map(u=>[u.text,u.voice.lang,u.lang]),[[COPY.trip.starting,'en-IN','en-IN']]);assert.equal(out.state(),'on');assert.equal(out.speaking(),true);
});
test('without a voice on the phone no words are given to the browser, and the page says so',()=>{
 for(const voices of [[],[voice('en-IN',false)]]){
  synth.voices=voices;synth.spoken=[];const out=make();out.begin();assert.deepEqual(synth.spoken.map(u=>u.text),['']);
  out.say('Turn left onto Brigade Road.');assert.equal(synth.spoken.length,1);mock.timers.tick(3000);assert.equal(out.state(),'none');
 }
 window.speechSynthesis=undefined;const out=make();out.begin();assert.equal(out.state(),'none');out.say('x');out.stop();
 // A list that comes late is used.
 window.speechSynthesis=synth;synth.voices=[];const late=make();late.begin();synth.voices=[voice('en-IN')];mock.timers.tick(3000);assert.equal(late.state(),'on');late.say('Turn left.');assert.equal(synth.spoken.at(-1).text,'Turn left.');
});
test('a new sentence replaces the old one, whose late end changes nothing',()=>{
 const out=make();out.begin();const [first]=synth.spoken;begun(first);out.say('Turn left.');assert.equal(synth.cancels,1);assert.equal(out.speaking(),true);first.onend();assert.equal(out.speaking(),true);assert.equal(out.state(),'on');
 begun(synth.spoken[1]);done(synth.spoken[1]);assert.equal(out.speaking(),false);out.say('Turn right.');assert.equal(synth.cancels,1);assert.equal(out.count(),2);
});
test('a voice that never ends does not hold up the next sentence for ever',()=>{
 const out=make();out.begin();begun(synth.spoken[0]);assert.equal(out.speaking(),true);mock.timers.tick(20000);assert.equal(out.speaking(),false);out.say('Turn left.');assert.equal(synth.spoken.at(-1).text,'Turn left.');
});
test('a browser that wants a press, or keeps silent, asks for one, and the press starts the voice again',()=>{
 for(const fail of [()=>synth.spoken.at(-1).onerror({error:'not-allowed'}),()=>mock.timers.tick(4000)]){
  const out=make();out.begin();begun(synth.spoken.at(-1));done(synth.spoken.at(-1));out.say('Turn left.');fail();assert.equal(out.state(),'blocked');assert.equal(out.speaking(),false);
  const before=synth.spoken.length;out.say('Turn right.');assert.equal(synth.spoken.length,before);out.toggle();assert.equal(out.state(),'on');assert.equal(synth.spoken.at(-1).text,COPY.trip.voiceOn);
  begun(synth.spoken.at(-1));done(synth.spoken.at(-1));
 }
 // Another failure of one sentence is only that.
 const out=make();out.begin();synth.spoken.at(-1).onerror({error:'audio-busy'});assert.equal(out.state(),'on');
});
test('mute ends the sentence at once, is remembered as off only, and lasts until the voice is turned on',()=>{
 const out=make();out.begin();out.toggle();assert.equal(out.state(),'muted');assert.equal(synth.speaking,false);assert.deepEqual([...kept.entries()],[['maps.trip-voice.v1','off']]);
 const before=synth.spoken.length;out.say('Turn left.');const next=make();next.begin();next.say('Turn left.');assert.equal(next.state(),'muted');assert.equal(synth.spoken.length,before);
 next.toggle();assert.equal(next.state(),'on');assert.equal(synth.spoken.at(-1).text,COPY.trip.voiceOn);assert.equal(kept.size,0);
 localStorage.getItem=localStorage.setItem=localStorage.removeItem=()=>{throw Error('blocked');};const blind=make();blind.begin();blind.toggle();assert.equal(blind.state(),'muted');
});
