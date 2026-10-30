"""Confined fault control for the existing native release/browser fixture.

Only exact run-labelled containers and the unique /native.py child are touched.
No product endpoint exposes this control. Cancellation always attempts recovery.
"""
from pathlib import Path
import json
import threading
import time
import sys
import hashlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'dev'))
from owned_process import run as owned_run


class OwnedFault(RuntimeError):
    def __init__(self, cause):
        super().__init__(cause)
        self.cause = cause
        self.details = None


class OutageController:
    def __init__(self, directory, graph, search, run_id):
        self.directory = Path(directory)
        self.directory.mkdir()
        self.graph, self.search, self.run_id = graph, search, run_id
        self.stop = threading.Event()
        self.thread = None
        self.rows = []
        self.errors = []
        self.paused = False
        self.suspended = False
        self.pid = None
        self.graph_verified = self.search_verified = True

    def command(self, argv):
        result = owned_run(argv, cwd=Path(__file__).resolve().parents[2], timeout=10, grace=2)
        if result.returncode:
            known = ['native_root_identity_mismatch', 'native_pid_identity_mismatch', 'native_tree_bound', 'native_listener_owner_missing', 'native_signal_not_observed', 'native_listener_still_answering', 'native_exit_not_observed', 'native_source_changed', 'native_restart_not_ready']
            cause = next((value for value in known if value in result.stderr), 'owned_fault_command_refused')
            fault = OwnedFault(cause)
            for line in result.stdout.splitlines():
                try:
                    data=json.loads(line)
                    if isinstance(data,dict) and set(data)=={'error_kind','states'} and data['error_kind']==cause and isinstance(data['states'],list) and len(data['states'])<=16 and all(value in {'R','S','D','T','t','Z','X','I'} for value in data['states']):fault.details=data
                except (TypeError,ValueError):pass
            raise fault
        return result.stdout.strip()

    def owner(self, name):
        value = self.command(['docker', 'inspect', '--format', '{{index .Config.Labels "mapsservice.release.composition.run"}}', name])
        if value != self.run_id:
            raise ValueError('owned_fault_label_mismatch')

    def search_signal(self, signal):
        # Bind PID, argv and Linux start ticks: a recycled PID is never signalled.
        native_sha=hashlib.sha256((Path(__file__).resolve().parents[2]/'scripts/discovery/native.py').read_bytes()).hexdigest()
        code = """from pathlib import Path
import os,signal,json,sys,hashlib,time,urllib.request
expected=json.loads(sys.argv[1]);operation=sys.argv[2]
assert hashlib.sha256(Path('/native.py').read_bytes()).hexdigest()==sys.argv[3],'native_source_changed'
processes={};roots=[]
for path in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  raw=path.read_bytes();args=raw.split(b'\\0')
  stat=(path.parent/'stat').read_text().rsplit(') ',1)[1].split()
  pid=int(path.parent.name);processes[pid]=(int(stat[1]),stat[19],hashlib.sha256(raw).hexdigest())
  if args[:2] in ([b'python3',b'/native.py'],[b'/usr/bin/python3',b'/native.py']):roots.append(pid)
 except (OSError,ValueError,IndexError):continue
assert len(roots)==1,'native_root_identity_mismatch'
tree=set(roots)
for _ in range(16):
 added={pid for pid,v in processes.items() if v[0] in tree}
 if added<=tree:break
 tree|=added
assert 0<len(tree)<=16,'native_tree_bound'
rows=[[pid,processes[pid][1],processes[pid][2]] for pid in sorted(tree)]
assert expected is None or rows==expected,'native_pid_identity_mismatch'
# Bind the actual private HTTP listener, including inherited multiprocess
# sockets, to this exact source-pinned native service tree.
inodes=set()
for name in ['/proc/net/tcp','/proc/net/tcp6']:
 for line in Path(name).read_text().splitlines()[1:]:
  fields=line.split()
  if fields[1].endswith(':1F90') and fields[3]=='0A':inodes.add(fields[9])
owners=set()
for pid in tree:
 for fd in (Path('/proc')/str(pid)/'fd').iterdir():
  try:target=os.readlink(fd)
  except OSError:continue
  if target.startswith('socket:[') and target[8:-1] in inodes:owners.add(pid)
assert owners,'native_listener_owner_missing'
if operation=='STOP':
 # Terminate the actual owned listener, then prove process exit and transport
 # refusal. A supervisor pause is insufficient on this host's emulation path.
 for pid in reversed(sorted(tree)):os.kill(pid,signal.SIGTERM)
 for _ in range(200):
  remaining=[]
  for pid in tree:
   try:
    stat=(Path('/proc')/str(pid)/'stat').read_text().rsplit(') ',1)[1].split()
    if stat[19]==processes[pid][1] and stat[0]!='Z':remaining.append(pid)
   except OSError:pass
  if not remaining:break
  time.sleep(.01)
 else:raise RuntimeError('native_exit_not_observed')
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 try:
  with opener.open('http://127.0.0.1:8080/status?format=json',timeout=.3) as response:response.read()
 except (OSError,TimeoutError):pass
 else:raise RuntimeError('native_listener_still_answering')
print(json.dumps(rows))
"""
        return json.loads(self.command(['docker', 'exec', '--user', 'nominatim', self.search, 'python3', '-c', code, json.dumps(self.pid), signal, native_sha]))

    def search_restart(self):
        # A fixed mounted-source restart in this exact labelled disposable
        # container; database, original dump and application process stay live.
        self.command(['docker','exec','--detach','--user','nominatim',self.search,'python3','/native.py'])
        code="import urllib.request,time\no=urllib.request.build_opener(urllib.request.ProxyHandler({}))\nfor _ in range(100):\n try:\n  r=o.open('http://127.0.0.1:8080/status?format=json',timeout=.3);assert r.status==200;break\n except OSError:time.sleep(.05)\nelse:raise RuntimeError('native_restart_not_ready')"
        self.command(['docker','exec','--user','nominatim',self.search,'python3','-c',code])
        previous=self.pid
        self.pid=None
        try:
            current=self.search_signal('discover')
            if current==previous:raise OwnedFault('native_pid_identity_mismatch')
            self.pid=current
        except BaseException:
            self.pid=previous
            raise

    def state(self, value):
        if value not in {'graph', 'search', 'both', 'healthy'}:
            raise ValueError('invalid_owned_fault')
        self.owner(self.graph)
        self.owner(self.search)
        graph_off, search_off = value in {'graph', 'both'}, value in {'search', 'both'}
        if graph_off != self.paused:
            self.graph_verified = False
            self.paused = graph_off # Unknown command completion still requires recovery.
            self.command(['docker', 'pause' if graph_off else 'unpause', self.graph])
            paused = self.command(['docker', 'inspect', '--format', '{{.State.Paused}}', self.graph])
            if paused != str(graph_off).lower():
                raise ValueError('graph_pause_not_observed')
            self.graph_verified = True
        if search_off != self.suspended:
            self.search_verified = False
            self.suspended = search_off # Record attempted stop before signalling/probing.
            if search_off:self.search_signal('STOP')
            else:self.search_restart()
            self.search_verified = True

    def start(self):
        self.owner(self.graph)
        self.owner(self.search)
        self.pid = self.search_signal('discover')
        self.thread = threading.Thread(target=self.watch)
        self.thread.start()

    def watch(self):
        sequence = 1
        while not self.stop.wait(.02):
            path = self.directory / ('request-' + str(sequence) + '.json')
            if not path.exists():
                continue
            started = time.monotonic()
            status, cause = 'passed', 'none'
            state = 'unknown'
            try:
                raw = path.read_bytes()
                if len(raw) > 128:
                    raise ValueError('oversized_fault_request')
                request = json.loads(raw)
                if set(request) != {'id', 'state'} or type(request['id']) is not int or request['id'] != sequence:
                    raise ValueError('invalid_fault_sequence')
                if not isinstance(request['state'], str) or request['state'] not in {'graph', 'search', 'both', 'healthy'}:
                    raise ValueError('invalid_fault_state')
                state = request['state']
                self.state(state)
            except Exception as error:
                status, cause = 'failed', error.cause if isinstance(error, OwnedFault) else 'owned_fault_refused'
                self.errors.append(cause)
            row = dict(operation='owned_dependency_fault', stage=state, run_id=self.run_id,
                       id=sequence, status=status, error_kind=cause,
                       elapsed_seconds=time.monotonic() - started)
            self.rows.append(row)
            ack = self.directory / ('ack-' + str(sequence) + '.json')
            temporary = ack.with_suffix('.tmp')
            temporary.write_text(json.dumps(row) + '\n')
            temporary.replace(ack)
            sequence += 1

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=25)
            if self.thread.is_alive():
                raise RuntimeError('owned_fault_controller_still_running')
        try:
            self.state('healthy')
        except Exception:
            self.errors.append('owned_fault_recovery_refused')
        result = dict(status='failed' if self.errors else 'passed', native_tree_members=len(self.pid or []), operations=self.rows,
                      errors=self.errors, graph_resumed=not self.paused and self.graph_verified, search_resumed=not self.suspended and self.search_verified)
        (self.directory / 'controller.json').write_text(json.dumps(result, indent=2) + '\n')
        if self.errors:
            raise RuntimeError('owned_fault_control_failed')
        return result
