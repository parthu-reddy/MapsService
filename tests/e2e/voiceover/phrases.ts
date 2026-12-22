// What VoiceOver said, and whether it is what the user approved. No VoiceOver here, so all of it is unit tested.
export type Heard={at:number;text:string};
export type KeyPhrase={step:string;spoken:string};
export type Outcome='awaiting approval'|'matches approval';
export const clean=(text:string)=>text.replace(/\s+/g,' ').trim();

/** Collects each new phrase from a source that only knows the last one. A phrase replaced within one poll is missed. */
export class Listener{
 readonly heard:Heard[]=[];
 #last:()=>Promise<string>;#every:number;#running:Promise<void>|null=null;#stop=false;#failure:unknown=null;
 constructor(last:()=>Promise<string>,every=100){this.#last=last;this.#every=every;}
 start(){
  this.#stop=false;
  this.#running??=(async()=>{let misses=0,previous='';while(!this.#stop){
   try{const text=clean(await this.#last());misses=0;if(text&&text!==previous){previous=text;this.heard.push({at:Date.now(),text});}}
   // VoiceOver may be too busy for one question. Ten in a row means that it is gone, or that it may not be asked.
   catch(e){if(++misses>=10){this.#failure=e;return;}}
   await new Promise(r=>setTimeout(r,this.#every));
  }})();
 }
 async stop(){this.#stop=true;await this.#running;this.#running=null;}
 /** The first phrase from position `from` that matches. Phrases heard before `from` never count. */
 async expect(step:string,pattern:RegExp,from:number,timeout:number):Promise<string>{
  const end=Date.now()+timeout;
  for(;;){
   const found=this.heard.slice(from).find(h=>pattern.test(h.text));if(found)return found.text;
   if(this.#failure)throw new Error(`${step}: VoiceOver stopped answering`,{cause:this.#failure});
   if(Date.now()>=end)throw new Error(`${step}: nothing spoken matched ${pattern}. Heard: ${JSON.stringify(this.heard.slice(from).map(h=>h.text))}`);
   await new Promise(r=>setTimeout(r,this.#every));
  }
 }
}

/** One phrase for each pattern, each spoken after the one before it. */
export function inOrder(heard:Heard[],wanted:{step:string;pattern:RegExp}[]):KeyPhrase[]{
 let from=0;
 return wanted.map(({step,pattern})=>{
  const i=heard.findIndex((h,n)=>n>=from&&pattern.test(h.text));
  if(i<0)throw new Error(`${step}: not spoken in this order: ${pattern}. Heard: ${JSON.stringify(heard.map(h=>h.text))}`);
  from=i+1;return {step,spoken:heard[i].text};
 });
}

export type Approved=Record<string,KeyPhrase[]>;
/** Without an approval nothing passes: it waits. With one, any changed, missing, extra or reordered phrase throws. */
export function judge(key:string,spoken:KeyPhrase[],approved:Approved):Outcome{
 if(!spoken.length||spoken.some(p=>!p.step||!clean(p.spoken)))throw new Error(`${key}: no phrase to judge`);
 if(!Object.hasOwn(approved,key))return 'awaiting approval';
 const line=(p?:KeyPhrase)=>p?`${p.step}: "${clean(p.spoken)}"`:'nothing';
 const before=approved[key],changed=Array.from({length:Math.max(before.length,spoken.length)},(_,i)=>[line(before[i]),line(spoken[i])]).filter(([a,b])=>a!==b);
 if(changed.length)throw new Error(`${key}: changed since approval. ${changed.map(([a,b])=>`Approved ${a}; heard ${b}`).join('. ')}`);
 return 'matches approval';
}
