#!/usr/bin/env python3
"""Run the hosted/local CI gates with retained commands and failure evidence."""
from pathlib import Path
import datetime,hashlib,json,os,shutil,subprocess,sys,time,re
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Only fixed stage identifiers and numeric outcomes reach hosted artifacts. Raw
# subprocess text remains local: tests may exercise private request values.
STAGES=('go-version','node-version','npm-version','repository-guard','foundation',
        'map-contracts','browser-scopes','go-modules','go-vet','integration-compile',
        'go-race','proxy-module','http-contract','api-types','web-build','contracts-check',
        'maintenance','deploy','performance','performance-node')
def safe_go_failures(output):
 # A Go test may name a subtest with private fixture data. Emit only identifiers
 # that actually name a declared top-level test, never Output or subtest text.
 names={match for p in (ROOT/'internal').rglob('*_test.go') for match in re.findall(r'func\s+(Test[A-Za-z0-9_]+)\s*\(',p.read_text())}
 names.update(match for p in (ROOT/'cmd').rglob('*_test.go') for match in re.findall(r'func\s+(Test[A-Za-z0-9_]+)\s*\(',p.read_text()))
 failures=set()
 for line in output.splitlines():
  try:record=json.loads(line)
  except (ValueError,TypeError):continue
  if not isinstance(record,dict) or record.get('Action')!='fail':continue
  package=record.get('Package','');value=record.get('Test','')
  if not isinstance(value,str):continue
  test=value.split('/')[0]
  if not isinstance(package,str) or not re.fullmatch(r'mapsservice\.local/maps/(?:internal|cmd)/[A-Za-z0-9_/]+',package):continue
  if test and test not in names:continue
  failures.add((package,test))
 return [{'package':package,'test':test} for package,test in sorted(failures)]
def unittest_records(path,section):
 # unittest_outcomes.py records tests and fixtures keyed by test id (module.Class.method, module.Class). Keep only keys
 # that are plain dotted identifiers, so nothing but test-source symbols reaches the hosted log.
 try:records=json.loads(path.read_text())[section]
 except (OSError,ValueError,KeyError,TypeError):return {}
 if not isinstance(records,dict):return {}
 return {key:value for key,value in sorted(records.items()) if re.fullmatch(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+',key)}
def safe_seconds(value):
 # A finite, non-negative plain number to the millisecond, or None.
 if type(value) not in (int,float) or not 0<=value<float('inf'):return None
 return round(float(value),3)
def safe_unittest_outcomes(path):
 known={'ok','skipped','failed','error','expected_failure','unexpected_success'}
 return {test:record['outcome'] for test,record in unittest_records(path,'tests').items() if isinstance(record,dict) and record.get('outcome') in known}
def python_times(path):
 tests={test:safe_seconds(record.get('seconds')) for test,record in unittest_records(path,'tests').items() if isinstance(record,dict)}
 tests={test:seconds for test,seconds in tests.items() if seconds is not None}
 fixtures={name:safe_seconds(value) for name,value in unittest_records(path,'fixtures').items()}
 # A fixture under a millisecond is noise: unittest passes through these hooks for every class.
 fixtures={name:seconds for name,seconds in fixtures.items() if seconds}
 return {'test_seconds':tests,'fixture_seconds':fixtures} if tests or fixtures else {}
def node_times(path,root):
 # node_times_reporter.mjs writes one line per test (file, line, seconds) and per file (file, seconds). Only an existing
 # repository test file, a line number and seconds are copied; whatever else a line holds is dropped. Tests are a list:
 # tests generated in a loop share their line and each keeps its own entry.
 try:lines=path.read_text().splitlines()
 except (OSError,ValueError):return {}
 tests,files=[],{}
 for text in lines:
  try:
   record=json.loads(text)
   file=Path(record['file']).relative_to(root).as_posix();seconds=safe_seconds(record['seconds']);line=record.get('line')
  except (ValueError,KeyError,TypeError):continue
  if seconds is None or not re.fullmatch(r'(?:tests/(?:map|performance)/[A-Za-z0-9_-]+\.test|scripts/testing/browser_scopes)\.mjs',file) or not (root/file).is_file():continue
  if 'line' not in record:files[file]=seconds
  elif type(line) is int and line>0:tests.append([file,line,seconds])
 return {'test_seconds':tests,'file_seconds':files} if tests or files else {}
def times_line(stage,run,root):
 # The hosted line with every test's seconds, or None. It has no exit_code: pipeline_report.py reads that as a finished stage.
 if stage in UNITTEST_STAGES:times=python_times(run/f'{stage}-outcomes.json')
 elif stage in TIMED_NODE_STAGES:times=node_times(run/f'{stage}-times.jsonl',root)
 else:return None
 return json.dumps({'operation':'foundation_ci','stage':stage,**times},separators=(',',':')) if times else None
def timed_node(run,stage,*argv):
 # The spec reporter keeps the output safe_node_failures reads; the second reporter records places and seconds.
 return ['node',*argv[:1],'--test-reporter=spec','--test-reporter-destination=stdout','--test-reporter=./scripts/dev/node_times_reporter.mjs','--test-reporter-destination='+str(run/f'{stage}-times.jsonl'),*argv[1:]]
def safe_node_failures(output):
 # node --test names a test in free text, and its assertion prints values. Keep only where the test and its failing
 # line are: a repository test file that exists, and line numbers (foundation-checks run 50298497494 named none).
 failures=[]
 for block in re.split(r'(?m)^test at ',output)[1:]:
  head=re.match(r'(tests/(?:map|performance)/[A-Za-z0-9_-]+\.test\.mjs):(\d+):\d+\s*$',block.split('\n',1)[0])
  if not head or not (ROOT/head[1]).is_file():continue
  line=re.search(re.escape(head[1])+r':(\d+):\d+',block.split('\n',1)[-1])
  failures.append({'package':head[1],'test':'line '+head[2],'failed_at':'line '+line[1] if line else ''})
 return failures
def public_summary(commands, errors, complete):
 return {'version':1,'operation':'foundation_ci','complete':complete,
         'passed':complete and not errors,'production_ready':False,
         'commands':[{'index':i,'stage':STAGES[i],'exit_code':c['exit_code'],
                      'timed_out':c['timed_out'],'timeout_seconds':c['timeout_seconds'],'elapsed_seconds':c['elapsed_seconds'],'failed_tests':c.get('failed_tests',[])}
                     for i,c in enumerate(commands)],
         'error_codes':sorted(set(errors))}
UNITTEST_STAGES=('foundation','maintenance','deploy','performance')
NODE_STAGES=('map-contracts','performance-node')
TIMED_NODE_STAGES=('map-contracts','browser-scopes','performance-node')
def go_workers(environ,cpus):
 return str(cpus or 2) if environ.get('GITHUB_ACTIONS')=='true' else '2'
def main():
 install_cancellation()
 # Two Go workers keep a developer's machine responsive; GitHub's runner is ours alone, so it uses every core.
 cores=go_workers(os.environ,os.cpu_count())
 run=ROOT/'evidence/P03/ci-runs'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);go=shutil.which('go') or str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS=cores,GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p='+cores,MAPS_HTTP_EVIDENCE=str(run/'http-observations.jsonl'),MAPS_DEPLOY_TARGET=str(run/'no-deploy-target.json'));commands=[];errors=[]
 sequence=[[go,'version'],['node','--version'],['npm','--version'],['python3','scripts/dev/repository_guard.py'],['python3','scripts/dev/unittest_outcomes.py','tests/foundation',str(run/'foundation-outcomes.json')],timed_node(run,'map-contracts','--test','--test-concurrency=1',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/map').glob('*.test.mjs'))]),['node','--experimental-strip-types',*timed_node(run,'browser-scopes','--test','scripts/testing/browser_scopes.mjs')[1:]],[go,'mod','verify'],[go,'vet','./...'],[go,'test','-tags','integration','-run','^$','./...'],[go,'test','-race','-count=1','-json','./...'],[go,'-C','proxy','test','-race','-count=1','-timeout','120s','./...'],['node','scripts/dev/check_http_contract.mjs',str(run/'http-observations.jsonl')],['npm','--prefix','apps/web','run','contract:generate'],['npm','--prefix','apps/web','run','build'],['make','contracts-check'],['python3','scripts/dev/unittest_outcomes.py','tests/maintenance',str(run/'maintenance-outcomes.json')],['python3','scripts/dev/unittest_outcomes.py','tests/deploy',str(run/'deploy-outcomes.json')],['python3','scripts/dev/unittest_outcomes.py','tests/performance',str(run/'performance-outcomes.json')],timed_node(run,'performance-node','--test','--test-concurrency=1',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/performance').glob('*.test.mjs'))])]
 generated=ROOT/'apps/web/src/api-schema.d.ts';original=sha(generated)
 public_errors=[]
 def publish(complete=False):
  (run/'public-summary.json').write_text(json.dumps(public_summary(commands,public_errors,complete),indent=2)+'\n')
 publish()
 for i,argv in enumerate(sequence):
  started=time.monotonic();timed_out=False
  # Cold native/race instrumentation compilation needs its own bounded budget.
  # The performance node suite runs each generator test in real time (P14-T007's soak test alone ~17 s): 115 s on
  # 16 Dec 2026, 120 s (the old budget) on 17 Dec, and 322 s once P14-T020 added its cases (20 Dec, over 300 s).
  budget=600 if STAGES[i]=='performance-node' else 300 if STAGES[i] in ('go-vet','integration-compile','go-race','proxy-module') else 120
  try:
   p=owned_run(argv,cwd=ROOT,env=env,timeout=budget,grace=2);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:
   out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
   err=exc.stderr.decode() if isinstance(exc.stderr,bytes) else exc.stderr or ''
   code=124;timed_out=True
  except OSError:
   out,err,code='','CI executable unavailable',127
  (run/f'{i}.stdout').write_text(out);(run/f'{i}.stderr').write_text(err);commands.append({'argv':argv,'exit_code':code,'timed_out':timed_out,'timeout_seconds':budget,'elapsed_seconds':time.monotonic()-started})
  times=times_line(STAGES[i],run,ROOT)
  if times:print(times,flush=True)
  if STAGES[i] in UNITTEST_STAGES:
   # Every Python suite names its failed test ids in the hosted log (foundation-checks run 49230866846 named none).
   outcomes=safe_unittest_outcomes(run/f'{STAGES[i]}-outcomes.json')
   if code:commands[-1]['failed_tests']=[{'package':'tests/'+STAGES[i],'test':test} for test,outcome in outcomes.items() if outcome not in ('ok','skipped','expected_failure')]
   if STAGES[i]=='deploy':print(json.dumps({'operation':'foundation_ci','stage':'deploy','tests':outcomes}),flush=True)
   elif code:print(json.dumps({'operation':'foundation_ci','stage':STAGES[i],'failed_tests':commands[-1]['failed_tests']}),flush=True)
  if STAGES[i] in NODE_STAGES and code:
   commands[-1]['failed_tests']=safe_node_failures(out)
   print(json.dumps({'operation':'foundation_ci','stage':STAGES[i],'failed_tests':commands[-1]['failed_tests']}),flush=True)
  if STAGES[i]=='go-race' and code:
   commands[-1]['failed_tests']=safe_go_failures(out)
   print(json.dumps({'operation':'foundation_ci','stage':'go-race','failed_tests':commands[-1]['failed_tests']}),flush=True)
  if code:
   errors.append('CI gate failed: '+STAGES[i]+'; logs retained for command '+str(i));public_errors.append('GATE_FAILED')
  print(json.dumps({'operation':'foundation_ci','stage':STAGES[i],'index':i,'exit_code':code,'timed_out':timed_out}),flush=True)
  if i<3:
   expected=['go1.27.5','v24.16.0','11.13.0'][i]
   if expected not in out.strip().split():
    errors.append('Toolchain version differs: '+STAGES[i]);public_errors.append('TOOLCHAIN_MISMATCH')
  publish()
  if timed_out:break
 if sha(generated)!=original:
  errors.append('Generated OpenAPI types drift from source');public_errors.append('GENERATED_SCHEMA_DRIFT')
 publish(complete=len(commands)==len(sequence))
 report={'passed':not errors,'commands':commands,'errors':errors,'scope':'Actual local execution of the CI commands. Hosted workflow not dispatched; no source admission, production or full P03 acceptance.','inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'scripts/dev/repository_guard.py',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'apps/web/vite.config.ts',ROOT/'scripts/dev/owned_process.py',*list((ROOT/'tests/foundation').glob('*.py')),*list((ROOT/'tests/maintenance').glob('*.py')),*list((ROOT/'scripts/maintenance').glob('*.py')),*list((ROOT/'tests/deploy').glob('*.py')),*list((ROOT/'scripts/deploy').glob('*.py')),*[p for p in (ROOT/'tests/performance').rglob('*') if p.is_file()],*list((ROOT/'scripts/performance').glob('*.py')),*list((ROOT/'scripts/performance').glob('*.mjs')),ROOT/'scripts/dev/unittest_outcomes.py',ROOT/'scripts/dev/node_times_reporter.mjs',*list((ROOT/'tests/map').glob('*.test.mjs')),ROOT/'scripts/testing/browser_scopes.mjs',ROOT/'scripts/testing/browser_inventory.py',ROOT/'scripts/regional/verify.py',ROOT/'scripts/dev/lifecycle.py',ROOT/'.github/workflows/foundation.yml',ROOT/'contracts/openapi/maps-v1.json',ROOT/'apps/web/package-lock.json',ROOT/'tools/api-types/package-lock.json',ROOT/'scripts/dev/check_http_contract.mjs',ROOT/'scripts/dev/generate_api_types.mjs',*list((ROOT/'cmd').rglob('*.go')),*list((ROOT/'internal').rglob('*.go')),*list((ROOT/'internal').rglob('*.sql')),*list((ROOT/'internal').rglob('*.json')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]},'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()}};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'passed':not errors,'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
