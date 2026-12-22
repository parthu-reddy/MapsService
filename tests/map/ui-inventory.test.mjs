// The UI inventory lists every interactive element and test locator. Small fixtures only, never the real source.
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync,spawnSync} from 'node:child_process';
import {mkdirSync,mkdtempSync,readFileSync,rmSync,symlinkSync,unlinkSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {build,differences,inventorySpec,inventoryUi,match,merge,serialize} from '../../scripts/testing/ui_inventory.mjs';

const script=fileURLToPath(new URL('../../scripts/testing/ui_inventory.mjs',import.meta.url));
const UI=`import {Inspector} from './i';
export function Panel({items,open}){
 const Row=({i})=><li><button>Choose {i.name}</button></li>;
 return <section aria-label="Panel">
  <button aria-label="Close panel">x</button>
  <h2 id="h">Head</h2><ul aria-labelledby="h">{items.map(i=><li key={i}><button aria-label={'Select '+i}>{i}</button></li>)}</ul>
  <label>Wrapped name<input type="text"/></label>
  <label htmlFor="q">Linked name</label><input id="q"/>
  <button>{open?'Hide':'Show'}</button>
  <button aria-label={\`Stop \${items.length}\`}/>
  <summary>More <span>options</span></summary>
  <a href="#" title="Titled link"/>
  <textarea placeholder="Notes here"/>
  <select/>
  <button>Again</button><button>Again</button>
  <form><p role="status">Ready</p></form>
  <Inspector label="Road metadata"/>
  <button>Visible<span aria-hidden="true">→</span><b aria-hidden>*</b><i aria-hidden="false">shown</i></button>
  <div>plain</div>
 </section>;
}
`;
const SPEC=`import {test,expect} from '@playwright/test';
const NAME='Phone';
const open=async p=>p.getByRole('button',{name:'Open',exact:true});
test('signs in',async({page})=>{
 await page.getByLabel(NAME,{exact:true});
 await page.getByText(/unsaved work/i);
 await page
  .getByTestId('t');
 await page.locator('[role=status]').getByRole('list');
 await page.getByPlaceholder('p');await page.getByTitle(\`x \${NAME}\`);await page.getByAltText('alt');
});
for(const who of ['a','b'])test(\`\${who} signs out\`,async({page})=>{await page.getByRole('button',{name:'Open'});});
`;
const FIXTURE="export const field=p=>p.getByLabel('Helper field');\n";
const TREE={'apps/web/src/Panel.tsx':UI,'tests/e2e/a/a.spec.ts':SPEC,'tests/e2e/a/fixtures.ts':FIXTURE,
 'tests/e2e/node_modules/x/x.spec.ts':"page.getByText('ignored');\n"};

const write=(root,name,text)=>{const file=path.join(root,name);mkdirSync(path.dirname(file),{recursive:true});writeFileSync(file,text);return file;};
const git=(root,...args)=>execFileSync('git',['-C',root,...args],{stdio:'pipe'});
function tree(t,files=TREE){
 const root=mkdtempSync(path.join(tmpdir(),'ui-inventory-'));
 t.after(()=>rmSync(root,{recursive:true,force:true}));
 for(const [name,text] of Object.entries(files))write(root,name,text);
 git(root,'init','-q');git(root,'add','.');
 return root;
}
const ui=()=>inventoryUi('Panel.tsx',UI);
const spec=()=>inventorySpec('a.spec.ts',SPEC);
const names=element=>ui().filter(r=>r.element===element).map(r=>[r.name_source,r.literal,r.name]);

test('elements and each name source',()=>{
 assert.deepEqual(names('section'),[['aria-label','Panel','"Panel"']]);
 assert.deepEqual(names('ul'),[['aria-labelledby','h','"h"']]);
 assert.deepEqual(names('input'),[['wrapping-label','Wrapped name','Wrapped name'],['htmlfor-label','Linked name','Linked name']]);
 assert.deepEqual(names('summary'),[['text','More options','More options']]);
 assert.deepEqual(names('a'),[['title','Titled link','"Titled link"']]);
 assert.deepEqual(names('textarea'),[['placeholder','Notes here','"Notes here"']]);
 for(const element of ['select','form','p'])assert.deepEqual(names(element),[['none',null,null]]);
 assert.deepEqual(names('Inspector'),[['label','Road metadata','"Road metadata"']]);
 assert.equal(ui().find(r=>r.element==='p').role,'status');
 assert.equal(ui().find(r=>r.element==='input').input_type,'text');
 assert.equal(ui().filter(r=>['div','label','h2','li'].includes(r.element)).length,0);
});

test('conditional, template, mapped and nested-component labels',()=>{
 const named=name=>ui().find(r=>r.name===name);
 assert.equal(named('"Close panel"').literal,'Close panel');
 assert.equal(named("{open?'Hide':'Show'}").literal,null);
 assert.equal(named('`Stop ${items.length}`').literal,null);
 assert.equal(named("'Select '+i").component,'Panel');
 assert.equal(named('Choose {i.name}').component,'Row');
});

test('duplicates get distinct keys',()=>{
 assert.equal(new Set(ui().filter(r=>r.name==='Again').map(r=>r.key)).size,2);
 assert.equal(new Set(ui().map(r=>r.key)).size,ui().length);
});

test('locators in tests, helpers and loops',()=>{
 const rows=spec(),find=(kind,name)=>rows.find(r=>r.kind===kind&&r.name===name);
 const helper=rows.find(r=>r.kind==='getByRole'&&r.exact===true);
 assert.deepEqual([helper.role,helper.literal,helper.test],['button','Open',null]);
 const variable=find('getByLabel','NAME');
 assert.deepEqual([variable.literal,variable.exact,variable.test],[null,true,'signs in']);
 assert.equal(find('getByText','/unsaved work/i').literal,null);
 assert.equal(find('getByTestId',"'t'").line,8);
 assert.equal(find('locator',"'[role=status]'").literal,'[role=status]');
 assert.equal(find('getByRole',null).role,'list');
 for(const kind of ['getByPlaceholder','getByTitle','getByAltText'])assert.ok(rows.some(r=>r.kind===kind),kind);
 assert.ok(rows.some(r=>r.test==='`${who} signs out`'));
 assert.equal(inventorySpec('fixtures.ts',FIXTURE)[0].test,null);
});

test('an unrelated line moves lines but not keys',()=>{
 const before=ui(),after=inventoryUi('Panel.tsx','// added\n'+UI);
 assert.deepEqual(after.map(r=>r.key),before.map(r=>r.key));
 assert.deepEqual(after.map(r=>r.line),before.map(r=>r.line+1));
});

test('non-ASCII text before an element keeps its line and name',()=>{
 const [row]=inventoryUi('B.tsx','const a="é😀ಕ";\n'.repeat(40)+'export const B=()=><button>Café 😀</button>;\n');
 assert.deepEqual([row.line,row.name,row.literal,row.component],[41,'Café 😀','Café 😀','B']);
});

test('text under aria-hidden is not part of a name',()=>{
 assert.equal(ui().find(r=>r.literal?.startsWith('Visible')).literal,'Visibleshown');
});

test('a test is test() or a name given to .extend()',()=>{
 const source="const journey=base.extend({});\njourney('walks',async p=>p.getByText('a'));\notherTest('no',async p=>p.getByText('b'));\n";
 assert.deepEqual(inventorySpec('x.spec.ts',source).map(r=>r.test),['walks',null]);
});

const MATCH_UI=`export const M=({on,id,kind})=><main>
 <button>Save area</button><button>Cancel</button><button>{on?'Show':'Hide'}</button><button aria-label={'Select '+id}/>
 <button>{kind==='road'?label:other}</button>
 <a href="#">Save area</a><input aria-label="Latitude"/><input type={kind} aria-label="Unknown kind"/>
 <label>Ferries<input type="checkbox"/></label><Inspector label="Road notes"/><button title="Titled">{}</button>
</main>;`;
test('a locator meets a name only by the rules Playwright uses',()=>{
 const rows=inventoryUi('M.tsx',MATCH_UI);
 const of=(call)=>{const found=match(inventorySpec('m.spec.ts',`page.${call};`)[0],rows);
  return [found.match,found.ui.map(key=>rows.find(r=>r.key===key).element).sort()];};
 assert.deepEqual(of("getByRole('button',{name:'save'})"),['substring',['button']]);
 assert.deepEqual(of("getByRole('button',{name:'save',exact:true})"),['none',[]]);
 assert.deepEqual(of("getByRole('button',{name:'save area'})"),['exact',['button']]);
 assert.deepEqual(of("getByRole('link',{name:'Save area',exact:true})"),['exact',['a']]);
 assert.deepEqual(of("getByRole('button',{name:'Hide',exact:true})"),['partial',['button']]);
 assert.deepEqual(of("getByRole('button',{name:'Select'})"),['pattern',['button']]);
 assert.deepEqual(of("getByRole('button',{name:'road',exact:true})"),['none',[]],'a compared string is not a name');
 assert.deepEqual(of("getByRole('button',{name:'Select 7'})"),['pattern',['button']]);
 assert.deepEqual(of("getByRole('button',{name:'Pick 7'})"),['none',[]]);
 assert.deepEqual(of("getByRole('button',{name:/^canc/i})"),['substring',['button']]);
 assert.deepEqual(of("getByRole('textbox',{name:'Latitude'})"),['exact',['input']]);
 assert.deepEqual(of("getByRole('spinbutton',{name:'Latitude'})"),['none',[]]);
 assert.deepEqual(of("getByRole('textbox',{name:'Unknown kind'})"),['partial',['input']]);
 assert.deepEqual(of("getByRole('checkbox',{name:'Ferries'})"),['exact',['input']]);
 assert.deepEqual(of("getByRole('region',{name:'Road notes'})"),['partial',['Inspector']]);
 assert.deepEqual(of("getByLabel('Ferries')"),['exact',['input']]);
 assert.deepEqual(of("getByLabel('Cancel')"),['none',[]],'text content is not a label');
 assert.deepEqual(of("getByRole('button',{name:'Titled'})"),['exact',['button']]);
 for(const call of ["getByLabel(NAME)","getByRole('button',{name:`a ${b}`})","getByRole(kind,{name:'Cancel'})","getByRole('button',{name:'Cancel',exact:flag})"])
  assert.equal(of(call)[0],'dynamic',call);
 for(const call of ["locator('button')","getByRole('button')"])assert.deepEqual(of(call),['none',[]],call);
});

const report=(titles,file='a.spec.ts')=>JSON.stringify({config:{rootDir:'/elsewhere/tests/e2e/a'},suites:[{specs:[],suites:[{specs:
 titles.map(([title,status='passed'])=>({file,title,tests:[{results:[{status}]}]}))}]}]});
const manifest=(id,inputs,artifacts=[])=>JSON.stringify({id,status:'passed',inputs_sha256:Object.fromEntries(inputs.map(n=>[n,'0'])),
 artifacts:artifacts.map(name=>({path:name,sha256:'0'}))});
const OWNED={...TREE,
 'tests/e2e/a/a.spec.ts':`import {field} from './helper';
test('pins',async p=>{await p.getByRole('button',{name:'Close panel'});});
test('other',async p=>{await p.getByRole('button',{name:'Again'});});
const local=p=>p.getByText('helper in the spec');
`,
 'tests/e2e/a/helper.ts':"export const field=p=>p.getByRole('button',{name:'Again'});\nexport const lone=p=>p.getByText('helper only');\n",
 'tests/e2e/a/b.spec.ts':"test('b',async p=>{await p.getByRole('button',{name:'Close panel'});});\n",
 'tests/e2e/a.config.ts':"page.getByText('config');\n",'tests/e2e/a/types.d.ts':'declare const x:number;\n',
 'evidence/T1/manifest.json':manifest('T1',['evidence/T1/inputs/apps/web/src/Panel.tsx.snapshot','evidence/T1/inputs/internal/discovery/q.go.snapshot'],
  ['evidence/T1/run.json','evidence/T1/untracked/playwright.json']),
 'evidence/T1/run.json':'{"reports":["evidence/runs/one/playwright.json","evidence/T1/untracked/playwright.json"]}',
 'evidence/runs/one/playwright.json':report([['pins'],['other','skipped']]),
 'evidence/T2/manifest.json':manifest('T2',['apps/web/src/Panel.tsx','tests/e2e/a/b.spec.ts','apps/web/package.json']),
 'evidence/T3/manifest.json':manifest('T3',['apps/web/src/Panel.tsx']),
 'evidence/T4/manifest.json':manifest('T4',['apps/web/src/Panel.tsx'],['evidence/T4/playwright.json']),
 'evidence/T4/playwright.json':report([['renamed since']]),
 'evidence/T5/manifest.json':manifest('T5',['internal/discovery/q.go'])};
function owned(t){
 const root=tree(t,OWNED);
 write(root,'evidence/T1/untracked/playwright.json',report([['other']]));
 return root;
}
const selector=(map,name)=>map.selectors.filter(r=>r.name===name);

test('scenarios, their basis, titles from tracked reports only, and pins',t=>{
 const map=build(owned(t));
 assert.deepEqual(map.acceptance.map(r=>[r.scenario,r.basis,r.titles.map(x=>x.title),r.ui_files]),[
  ['T1','title',['pins'],['apps/web/src/Panel.tsx']],['T2','spec-file',[],['apps/web/src/Panel.tsx']],
  ['T3','none',[],['apps/web/src/Panel.tsx']],['T4','title',['renamed since'],['apps/web/src/Panel.tsx']]]);
 assert.deepEqual(map.acceptance[1].spec_files,['tests/e2e/a/b.spec.ts']);
 assert.deepEqual(map.pins,{'apps/web/package.json':['evidence/T2/manifest.json'],
  'internal/discovery/q.go':['evidence/T1/manifest.json','evidence/T5/manifest.json']});
});

test('one row per distinct selector, owned by title or by file',t=>{
 const map=build(owned(t));
 const [close]=selector(map,"'Close panel'"),[again]=selector(map,"'Again'"),[lone]=selector(map,"'helper only'");
 assert.equal(selector(map,"'Again'").length,1);
 assert.deepEqual(again.files,['tests/e2e/a/a.spec.ts','tests/e2e/a/helper.ts']);
 assert.equal(selector(map,"'config'").length,0);
 // T4's title no longer exists, so all of its file counts, by file only.
 assert.deepEqual([close.owners,close.owners_by_file],[['T1'],['T2','T4']]);
 assert.deepEqual([again.owners,again.owners_by_file],[[],['T1','T4']]);
 assert.deepEqual(lone.owners_by_file,['T1','T4']);
 assert.deepEqual(selector(map,"'helper in the spec'")[0].owners_by_file,['T1','T4']);
 const row=map.ui.find(r=>r.literal==='Close panel');
 assert.deepEqual([row.owners,row.owners_by_file,close.ui],[['T1'],['T2','T4'],[row.key]]);
 assert.ok(!('line' in row));
});

test('a moved line changes nothing',t=>{
 const root=owned(t),before=serialize(build(root));
 for(const name of ['apps/web/src/Panel.tsx','tests/e2e/a/a.spec.ts','tests/e2e/a/helper.ts'])write(root,name,'// added\n'+OWNED[name]);
 assert.equal(serialize(build(root)),before);
});

test('comparison reads only generated fields and reports each difference',t=>{
 const fresh=build(owned(t)),copy=()=>structuredClone(fresh);
 const annotated=copy();
 annotated.ui[0].target='kept';annotated.selectors[0].reason='x';annotated.notes=[];annotated.ui.reverse();
 assert.deepEqual(differences(fresh,annotated),[]);
 for(const group of ['ui','selectors','acceptance'])
  for(const [label,edit] of [['missing',rows=>rows.shift()],['extra',rows=>rows.push({...rows[0],key:'invented'})],
   ['changed',rows=>{rows[0][group==='acceptance'?'status':'owners']=['z'];}],['duplicate',rows=>rows.push({...rows[0]})]]){
   const saved=copy();edit(saved[group]);
   const found=differences(fresh,saved);
   assert.equal(found.length,1,`${group} ${label}`);
   assert.ok(found[0].startsWith(`${label} ${group} `),found[0]);
  }
 assert.deepEqual(differences(fresh,{...copy(),pins:{}}),['changed pins']);
 assert.equal(differences(fresh,{}).length,1);
});

test('writing keeps hand-made fields and refuses to lose one unnamed',t=>{
 const fresh=build(owned(t)),saved=structuredClone(fresh);
 const [first,second]=fresh.selectors;
 saved.selectors[0].target='kept';saved.selectors[0].owners=['stale'];
 saved.selectors.push({key:'gone',reason:'why'},{key:'unfilled'});
 assert.throws(()=>merge(fresh,saved),/not written: 1 row.*\ngone$/s);
 assert.throws(()=>merge(fresh,saved,['gone',second.key]),/--drop names no such row/);
 const merged=merge(fresh,saved,['gone']);
 assert.deepEqual(merged.selectors[0],{...first,target:'kept'});
 assert.equal(merged.selectors.length,fresh.selectors.length);
});

test('a syntax error, an unreadable file and an empty tree fail',t=>{
 const root=tree(t);
 for(const name of ['apps/web/src/Broken.tsx','tests/e2e/a/broken.ts']){
  write(root,name,'const = <a>;\n');
  assert.throws(()=>build(root),e=>e.message.includes(name+': cannot parse'));
  unlinkSync(path.join(root,name));
 }
 symlinkSync(path.join(root,'absent'),path.join(root,'apps/web/src/Gone.tsx'));
 assert.throws(()=>build(root),/Gone\.tsx/);
 unlinkSync(path.join(root,'apps/web/src/Gone.tsx'));
 unlinkSync(path.join(root,'apps/web/src/Panel.tsx'));
 assert.throws(()=>build(root),/apps\/web\/src: no files/);
});

test('the command writes, checks and fails with exit status 1, also through a symlink',t=>{
 const root=owned(t),link=path.join(root,'link.mjs'),map=path.join(root,'map.json');
 symlinkSync(script,link);
 const run=(file,...args)=>spawnSync(process.execPath,[file,'--root',root,...args],{encoding:'utf8',timeout:30000});
 const printed=run(script);
 assert.equal(printed.status,0,printed.stderr);
 assert.equal(run(link).stdout,printed.stdout);
 assert.equal(run(script,'--write',map).status,0);
 assert.equal(readFileSync(map,'utf8'),printed.stdout);
 const data=JSON.parse(printed.stdout);
 data.ui.find(r=>r.literal==='Close panel').target='kept';
 writeFileSync(map,serialize(data));
 assert.equal(run(script,'--check',map).status,0);
 write(root,'apps/web/src/Panel.tsx',UI.replace('Close panel','Shut panel'));
 const stale=run(script,'--check',map);
 assert.equal(stale.status,1);
 assert.match(stale.stderr,/stale, \d+ difference/);
 const filled=readFileSync(map,'utf8'),refused=run(script,'--write',map);
 assert.equal(refused.status,1);
 assert.match(refused.stderr,/Close panel/);
 assert.equal(readFileSync(map,'utf8'),filled,'a refused write leaves the file alone');
 const key=data.ui.find(r=>r.literal==='Close panel').key;
 assert.equal(run(script,'--write',map,'--drop',key).status,0);
 assert.equal(run(script,'--check',map).status,0);
 assert.equal(run(script,'--check',path.join(root,'absent.json')).status,1);
});

const PATTERN_UI=`export const P=({i,id,code,name,label,f})=><main>
 <input aria-label={'Stop '+(i+1)+' latitude'}/><input aria-label={'Stop '+(i+1)+' longitude'}/>
 <article aria-label="Selected permitted area"/><button>Inspect area {id}</button><button aria-label={\`Inspect area \${id}\`}/>
 <section aria-label={'PIN '+code}/><button>{name}</button><button aria-label={'Go '+name}/>
 <summary>Import area</summary><button>{f?'Open':'Close'} road selector</button><h2 aria-label={f?.name??'State unknown'}/>
</main>;`;
const patternRows=inventoryUi('P.tsx',PATTERN_UI);
const patterned=call=>{const found=match(inventorySpec('p.spec.ts',`page.${call};`)[0],patternRows);
 return [found.match,found.ui.map(key=>patternRows.find(r=>r.key===key).name).sort()];};
const LAT="'Stop '+(i+1)+' latitude'",LON="'Stop '+(i+1)+' longitude'",AREA=['Inspect area {id}','`Inspect area ${id}`'];

test('computed names reduce to static parts and gaps',()=>{
 const of=name=>patternRows.find(r=>r.name===name).patterns;
 assert.deepEqual(of(LAT),[['Stop ',null,' latitude']]);
 assert.deepEqual(of('Inspect area {id}'),[['Inspect area ',null]]);
 assert.deepEqual(of("{f?'Open':'Close'} road selector"),[['Close road selector'],['Open road selector']]);
 assert.equal(of('{name}'),undefined,'a bare gap is unknown');
 assert.equal(of("'Go '+name"),undefined,'two static characters are too few');
});

test('a written name fits a computed one by its static parts',()=>{
 assert.deepEqual(patterned("getByLabel('Stop 1 latitude')"),['pattern',[LAT]]);
 assert.deepEqual(patterned("getByLabel('Stop 1 latitude',{exact:true})"),['pattern',[LAT]]);
 assert.deepEqual(patterned("getByLabel('stop 1 latitude',{exact:true})"),['none',[]]);
 assert.deepEqual(patterned("getByLabel('Stop 1')"),['pattern',[LAT,LON]]);
 assert.deepEqual(patterned("getByLabel('Stop 1',{exact:true})"),['none',[]]);
 assert.deepEqual(patterned("getByLabel('LONGITUDE')"),['pattern',[LON]]);
 assert.deepEqual(patterned("getByRole('region',{name:'PIN 560001',exact:true})"),['pattern',["'PIN '+code"]]);
 assert.deepEqual(patterned("getByRole('button',{name:'anything else'})"),['none',[]]);
});

test('a computed test name meets written and computed element names',()=>{
 assert.deepEqual(patterned("getByRole('button',{name:'Inspect area '+id})"),['pattern',AREA]);
 assert.deepEqual(patterned('getByLabel(`Stop ${n} latitude`)'),['pattern',[LAT]]);
 assert.deepEqual(patterned("getByLabel('Halt '+n+' latitude')"),['none',[]],'first parts differ');
 assert.deepEqual(patterned("getByRole('article',{name:'Selected '+kind})"),['pattern',['"Selected permitted area"']]);
 assert.deepEqual(patterned("getByRole('button',{name:'Go '+name})"),['dynamic',[]]);
});

test('getByText meets rendered text only',()=>{
 assert.deepEqual(patterned("getByText('import')"),['substring',['Import area']]);
 assert.deepEqual(patterned("getByText('Import area',{exact:true})"),['exact',['Import area']]);
 assert.deepEqual(patterned("getByText('import area',{exact:true})"),['none',[]]);
 assert.deepEqual(patterned('getByText(/road selector/)'),['partial',["{f?'Open':'Close'} road selector"]]);
 assert.deepEqual(patterned("getByText('Selected permitted area')"),['none',[]],'an aria-label is not text');
});

test('the owner of a computed test name reaches the element',t=>{
 const root=tree(t,{'apps/web/src/B.tsx':'export const B=({id})=><button>Inspect area {id}</button>;\n',
  'tests/e2e/b.spec.ts':"test('P11',async p=>{await p.getByRole('button',{name:'Inspect area '+id});});\n",
  'evidence/P/manifest.json':manifest('P11-T007',['apps/web/src/B.tsx','tests/e2e/b.spec.ts'],['evidence/P/playwright.json']),
  'evidence/P/playwright.json':JSON.stringify({config:{rootDir:'/c/tests/e2e'},suites:[{specs:[{file:'b.spec.ts',title:'P11',tests:[{results:[{status:'passed'}]}]}]}]})});
 assert.deepEqual(build(root).ui.map(r=>[r.owners,r.owners_by_file]),[[['P11-T007'],[]]]);
});
