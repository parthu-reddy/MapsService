#!/usr/bin/env python3
"""Run the hosted/local CI gates with retained commands and failure evidence.

usage: ci.py [--group NAME]    one named group of stages; with no option every stage, as a developer runs it
"""
from pathlib import Path
import argparse,datetime,json,os,shutil,subprocess,sys,time,re
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import sha256 as sha
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
# Only fixed stage identifiers and numeric outcomes reach hosted artifacts. Raw
# subprocess text remains local: tests may exercise private request values.
# The Node performance suite in four shards, each a stage of its own, balanced on the seconds recorded on 22 Dec 2026
# (87, 87, 81 and 78). Every tests/performance test file is named in exactly one; files and tests run one at a time.
SHARDS={'performance-node-1':('p14-t020-replay.test.mjs',),
        'performance-node-2':('p14-t020-volley.test.mjs','p14-t017.test.mjs','mixed-public-load.test.mjs','load.test.mjs','benchmark.test.mjs'),
        'performance-node-3':('p14-t005.test.mjs','p14-t006.test.mjs'),
        'performance-node-4':('p14-t004.test.mjs','p14-t007.test.mjs')}
# Every stage, in the order a full run takes them.
STAGES=('repository-guard','npm-audit','design-budget','foundation','map-contracts','browser-scopes','go-modules','go-vet','staticcheck','govulncheck',
        'integration-compile','go-race','coverage-floor','proxy-module','http-contract','api-types','web-build','contracts-check','maintenance','deploy',
        'performance',*SHARDS)
# What --group runs; each stage is in exactly one. http-contract and coverage-floor read what go-race writes, so all three are in go.
GROUPS={'quick':('repository-guard','npm-audit','design-budget','foundation','map-contracts','browser-scopes','contracts-check','maintenance','deploy'),
        'go':('go-modules','go-vet','staticcheck','govulncheck','integration-compile','go-race','coverage-floor','proxy-module','http-contract'),
        'web':('api-types','web-build'),
        'performance':('performance',),
        **{shard:(shard,) for shard in SHARDS}}
# The required versions, and the tools each group's stages run: a run first checks the versions of its groups' tools.
VERSIONS={'go':'go1.27.5','node':'v24.16.0','npm':'11.13.0'}
GROUP_TOOLS={'quick':('go','node','npm'),'go':('go','node'),'web':('node','npm'),'performance':('node',),
             **{shard:('node',) for shard in SHARDS}}
# Seconds a stage may take, 120 when unnamed. Cold native/race instrumentation compilation needs its own bounded budget.
# The shards run each generator test in real time, 78 to 87 s recorded; 240 leaves room for a slow runner.
# The deploy suite starts many processes: 171 s on a quiet Mac (CP-138), 289 s on a busy one (24 December 2026).
BUDGETS={**dict.fromkeys(('go-vet','staticcheck','govulncheck','integration-compile','go-race','proxy-module'),300),**dict.fromkeys(SHARDS,240),'deploy':420}
def safe_go_failures(output):
 # A Go test may name a subtest with private fixture data. Emit only identifiers
 # that actually name a declared top-level test, never Output or subtest text. Of Output only the place is kept: a Go
 # test file of that package and a line number (publish-images run 52439224678 named a test and not its assertion).
 names={match for p in (ROOT/'internal').rglob('*_test.go') for match in re.findall(r'func\s+(Test[A-Za-z0-9_]+)\s*\(',p.read_text())}
 names.update(match for p in (ROOT/'cmd').rglob('*_test.go') for match in re.findall(r'func\s+(Test[A-Za-z0-9_]+)\s*\(',p.read_text()))
 failures,places=set(),{}
 for line in output.splitlines():
  try:record=json.loads(line)
  except (ValueError,TypeError):continue
  if not isinstance(record,dict) or record.get('Action') not in ('fail','output'):continue
  package=record.get('Package','');value=record.get('Test','')
  if not isinstance(value,str):continue
  test=value.split('/')[0]
  if not isinstance(package,str) or not re.fullmatch(r'mapsservice\.local/maps/(?:internal|cmd)/[A-Za-z0-9_/]+',package):continue
  if test and test not in names:continue
  whole=(package,value)
  if record['Action']=='output':
   place=re.match(r'\s+([a-z0-9_]+_test\.go):(\d+): ',str(record.get('Output','')))
   if place and (ROOT/package.removeprefix('mapsservice.local/maps/')/place[1]).is_file():places[whole]=place[1]+':'+place[2]
  else:failures.add(whole)
 # A subtest that passed also prints places, so only a failed one counts, and the deepest says most.
 found={}
 for whole in sorted(failures,key=lambda w:-w[1].count('/')):
  key=(whole[0],whole[1].split('/')[0]);found[key]=found.get(key) or places.get(whole,'')
 return [{'package':package,'test':test,'failed_at':at} for (package,test),at in sorted(found.items())]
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
def python_skips(path):
 # The ids recorded as skipped, so a reader of the hosted log sees every one. A SkipTest out of setUpClass or setUpModule
 # is recorded under "setUpClass (module.Class)" and none of its tests appear; the class or module is named instead.
 skipped={test for test,outcome in safe_unittest_outcomes(path).items() if outcome=='skipped'}
 try:records=json.loads(path.read_text())['tests'].items()
 except (OSError,ValueError,KeyError,TypeError,AttributeError):records=()
 for key,record in records:
  holder=re.fullmatch(r'(?:setUpClass|setUpModule) \(([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)\)',key)
  if holder and isinstance(record,dict) and record.get('outcome')=='skipped':skipped.add(holder[1])
 return sorted(skipped)
def python_times(path):
 tests={test:safe_seconds(record.get('seconds')) for test,record in unittest_records(path,'tests').items() if isinstance(record,dict)}
 tests={test:seconds for test,seconds in tests.items() if seconds is not None}
 fixtures={name:safe_seconds(value) for name,value in unittest_records(path,'fixtures').items()}
 # A fixture under a millisecond is noise: unittest passes through these hooks for every class.
 fixtures={name:seconds for name,seconds in fixtures.items() if seconds}
 skipped=python_skips(path)
 return {'test_seconds':tests,'fixture_seconds':fixtures,'skipped':skipped} if tests or fixtures or skipped else {}
def node_times(path,root):
 # node_times_reporter.mjs writes one line per test (file, line, seconds, and skipped when it was) and per file (file,
 # seconds). Only an existing repository test file, a line number, seconds and that mark are copied; whatever else a line
 # holds is dropped. Tests are a list: tests generated in a loop share their line and each keeps its own entry.
 try:lines=path.read_text().splitlines()
 except (OSError,ValueError):return {}
 tests,files,skipped=[],{},[]
 for text in lines:
  try:
   record=json.loads(text)
   file=Path(record['file']).relative_to(root).as_posix();seconds=safe_seconds(record['seconds']);line=record.get('line')
  except (ValueError,KeyError,TypeError):continue
  if seconds is None or not re.fullmatch(r'(?:tests/(?:map|performance)/[A-Za-z0-9_-]+\.test|scripts/testing/browser_scopes)\.mjs',file) or not (root/file).is_file():continue
  if 'line' not in record:files[file]=seconds
  elif type(line) is int and line>0:
   tests.append([file,line,seconds])
   if record.get('skipped') is True:skipped.append([file,line])
 return {'test_seconds':tests,'file_seconds':files,'skipped':skipped} if tests or files else {}
def times_line(stage,run,root):
 # The hosted line with every test's seconds and every skipped test, or None. It has no exit_code: pipeline_report.py reads that as a finished stage.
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
def budget_findings(output):
 # The budget and the Go scanners print names from the source, public advisories and numbers; a traceback or any other line
 # stays in the kept log.
 return [line.strip()[:300] for line in output.splitlines() if re.match(r'  (go_complexity|go_identical|python_copies|silent_5xx|staticcheck|govulncheck): ',line)][:40]
def public_summary(commands, errors, complete):
 return {'version':1,'operation':'foundation_ci','complete':complete,
         'passed':complete and not errors,'production_ready':False,
         'commands':[{'index':i,'stage':c['stage'],'exit_code':c['exit_code'],
                      'timed_out':c['timed_out'],'timeout_seconds':c['timeout_seconds'],'elapsed_seconds':c['elapsed_seconds'],'failed_tests':c.get('failed_tests',[])}
                     for i,c in enumerate(commands)],
         'error_codes':sorted(set(errors))}
UNITTEST_STAGES=('foundation','maintenance','deploy','performance')
NODE_STAGES=('map-contracts',*SHARDS)
TIMED_NODE_STAGES=('map-contracts','browser-scopes',*SHARDS)
def go_workers(environ,cpus):
 return str(cpus or 2) if environ.get('GITHUB_ACTIONS')=='true' else '2'
def parse_args(argv):
 parser=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter,allow_abbrev=False)
 parser.add_argument('--group',choices=tuple(GROUPS))
 return parser.parse_args(argv)
def main(argv=()):
 group=parse_args(argv).group
 groups=(group,) if group else tuple(GROUPS)
 selected=[stage for stage in STAGES if any(stage in GROUPS[name] for name in groups)]
 tools=[tool for tool in VERSIONS if any(tool in GROUP_TOOLS[name] for name in groups)]
 install_cancellation()
 # Two Go workers keep a developer's machine responsive; GitHub's runner is ours alone, so it uses every core.
 cores=go_workers(os.environ,os.cpu_count())
 run=ROOT/'evidence/P03/ci-runs'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);go=shutil.which('go') or str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS=cores,GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p='+cores,MAPS_HTTP_EVIDENCE=str(run/'http-observations.jsonl'),MAPS_DEPLOY_TARGET=str(run/'no-deploy-target.json'));commands=[];errors=[]
 version_commands={'go':[go,'version'],'node':['node','--version'],'npm':['npm','--version']}
 sequence={'repository-guard':['python3','scripts/dev/repository_guard.py'],
           'npm-audit':['python3','scripts/security/npm_audit.py'],
           'design-budget':['python3','scripts/dev/design_budget.py'],
           'foundation':['python3','scripts/dev/unittest_outcomes.py','--jobs=4','tests/foundation',str(run/'foundation-outcomes.json')],
           'map-contracts':timed_node(run,'map-contracts','--test','--test-concurrency=1',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'tests/map').glob('*.test.mjs'))]),
           'browser-scopes':['node','--experimental-strip-types',*timed_node(run,'browser-scopes','--test','scripts/testing/browser_scopes.mjs')[1:]],
           'go-modules':[go,'mod','verify'],
           'go-vet':[go,'vet','./...'],
           'staticcheck':['python3','scripts/dev/static_check.py'],
           'govulncheck':['python3','scripts/security/go_vulnerabilities.py'],
           'integration-compile':[go,'test','-tags','integration','-run','^$','./...'],
           'go-race':[go,'test','-race','-cover','-count=1','-json','./...'],
           'coverage-floor':['python3','scripts/dev/coverage_floor.py',str(run/f"{selected.index('go-race') if 'go-race' in selected else 0}.stdout")],
           'proxy-module':[go,'-C','proxy','test','-race','-count=1','-timeout','120s','./...'],
           'http-contract':['node','scripts/dev/check_http_contract.mjs',str(run/'http-observations.jsonl')],
           'api-types':['npm','--prefix','apps/web','run','contract:generate'],
           'web-build':['npm','--prefix','apps/web','run','build'],
           'contracts-check':['make','contracts-check'],
           'maintenance':['python3','scripts/dev/unittest_outcomes.py','tests/maintenance',str(run/'maintenance-outcomes.json')],
           'deploy':['python3','scripts/dev/unittest_outcomes.py','--jobs=4','tests/deploy',str(run/'deploy-outcomes.json')],
           'performance':['python3','scripts/dev/unittest_outcomes.py','tests/performance',str(run/'performance-outcomes.json')],
           **{shard:timed_node(run,shard,'--test','--test-concurrency=1',*['tests/performance/'+name for name in files]) for shard,files in SHARDS.items()}}
 # Drift of the generated types is judged only where api-types writes them.
 generated=ROOT/'apps/web/src/api-schema.d.ts';original=sha(generated) if 'api-types' in selected else None
 public_errors=[];toolchain=[]
 def publish(complete=False):
  (run/'public-summary.json').write_text(json.dumps(public_summary(commands,public_errors,complete),indent=2)+'\n')
 def execute(name,argv,budget):
  started=time.monotonic();timed_out=False
  try:
   p=owned_run(argv,cwd=ROOT,env=env,timeout=budget,grace=2);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:
   out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
   err=exc.stderr.decode() if isinstance(exc.stderr,bytes) else exc.stderr or ''
   code=124;timed_out=True
  except OSError:
   out,err,code='','CI executable unavailable',127
  (run/f'{name}.stdout').write_text(out);(run/f'{name}.stderr').write_text(err)
  return out,{'argv':argv,'exit_code':code,'timed_out':timed_out,'timeout_seconds':budget,'elapsed_seconds':time.monotonic()-started}
 publish()
 # A tool of another version stops the run before any stage.
 for tool in tools:
  out,record=execute(tool+'-version',version_commands[tool],120);toolchain.append(record)
  if record['exit_code'] or VERSIONS[tool] not in out.strip().split():
   errors.append('Toolchain version differs: '+tool);public_errors.append('TOOLCHAIN_MISMATCH')
   print(json.dumps({'operation':'foundation_ci','toolchain':tool,'error':'TOOLCHAIN_MISMATCH'}),flush=True)
 for i,stage in enumerate([] if errors else selected):
  out,record=execute(str(i),sequence[stage],BUDGETS.get(stage,120));code,timed_out=record['exit_code'],record['timed_out']
  commands.append({'stage':stage,**record})
  times=times_line(stage,run,ROOT)
  if times:print(times,flush=True)
  if stage in UNITTEST_STAGES:
   # Every Python suite names its failed test ids in the hosted log (foundation-checks run 49230866846 named none).
   outcomes=safe_unittest_outcomes(run/f'{stage}-outcomes.json')
   if code:commands[-1]['failed_tests']=[{'package':'tests/'+stage,'test':test} for test,outcome in outcomes.items() if outcome not in ('ok','skipped','expected_failure')]
   if stage=='deploy':print(json.dumps({'operation':'foundation_ci','stage':'deploy','tests':outcomes}),flush=True)
   elif code:print(json.dumps({'operation':'foundation_ci','stage':stage,'failed_tests':commands[-1]['failed_tests']}),flush=True)
  if stage in NODE_STAGES and code:
   commands[-1]['failed_tests']=safe_node_failures(out)
   print(json.dumps({'operation':'foundation_ci','stage':stage,'failed_tests':commands[-1]['failed_tests']}),flush=True)
  if stage in ('design-budget','staticcheck','govulncheck') and code:print(json.dumps({'operation':'foundation_ci','stage':stage,'findings':budget_findings(out)}),flush=True)
  if stage=='go-race' and code:
   commands[-1]['failed_tests']=safe_go_failures(out)
   print(json.dumps({'operation':'foundation_ci','stage':'go-race','failed_tests':commands[-1]['failed_tests']}),flush=True)
  if code:
   errors.append('CI gate failed: '+stage+'; logs retained for command '+str(i));public_errors.append('GATE_FAILED')
  print(json.dumps({'operation':'foundation_ci','stage':stage,'index':i,'exit_code':code,'timed_out':timed_out}),flush=True)
  publish()
  if timed_out:break
 if original is not None and sha(generated)!=original:
  errors.append('Generated OpenAPI types drift from source');public_errors.append('GENERATED_SCHEMA_DRIFT')
 publish(complete=len(commands)==len(selected))
 report={'passed':not errors,'group':group,'toolchain':toolchain,'commands':commands,'errors':errors,'scope':'Actual local execution of the CI commands. Hosted workflow not dispatched; no source admission, production or full P03 acceptance.','inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'scripts/dev/repository_guard.py',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'apps/web/vite.config.ts',ROOT/'scripts/dev/owned_process.py',*list((ROOT/'tests/foundation').glob('*.py')),*list((ROOT/'tests/maintenance').glob('*.py')),*list((ROOT/'scripts/maintenance').glob('*.py')),*list((ROOT/'tests/deploy').glob('*.py')),*list((ROOT/'scripts/deploy').glob('*.py')),*[p for p in (ROOT/'tests/performance').rglob('*') if p.is_file()],*list((ROOT/'scripts/performance').glob('*.py')),*list((ROOT/'scripts/performance').glob('*.mjs')),ROOT/'scripts/dev/unittest_outcomes.py',ROOT/'scripts/dev/node_times_reporter.mjs',*list((ROOT/'tests/map').glob('*.test.mjs')),ROOT/'scripts/testing/browser_scopes.mjs',ROOT/'scripts/testing/browser_inventory.py',ROOT/'scripts/regional/verify.py',ROOT/'scripts/dev/lifecycle.py',ROOT/'.github/workflows/foundation.yml',ROOT/'contracts/openapi/maps-v1.json',ROOT/'apps/web/package-lock.json',ROOT/'tools/api-types/package-lock.json',ROOT/'scripts/dev/check_http_contract.mjs',ROOT/'scripts/dev/generate_api_types.mjs',*list((ROOT/'cmd').rglob('*.go')),*list((ROOT/'internal').rglob('*.go')),*list((ROOT/'internal').rglob('*.sql')),*list((ROOT/'internal').rglob('*.json')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]},'artifacts_sha256':{p.name:sha(p) for p in run.iterdir() if p.is_file()}};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'passed':not errors,'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
