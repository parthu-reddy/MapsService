#!/usr/bin/env python3
"""Reclaim duplicate generated binary storage with verified APFS copy-on-write clones."""
from pathlib import Path
import argparse,ctypes,datetime as dt,errno,fcntl,hashlib,json,os,re,shlex,shutil,stat,subprocess,sys,time,uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cleanup
ALLOW=re.compile(r'^\.tools/(?:mapexperience|directions-browser)/\d{8}T\d{6}\.\d{6}Z/maps-(?:assets|public|edge)$|^\.tools/P03/repository-hygiene/\d{8}T\d{6}\.\d{6}Z/native/image/maps-(?:db|edge|spatial|routing|probe)$|^\.tools/dev/test-[0-9a-f]{10}/(?:image|operator-image)/maps-(?:db|edge|spatial|routing|probe)$|^\.tools/P(?:03|04|05|06|07|08|09|10|11|12|13)/[a-z][a-z0-9-]*/\d{8}T\d{6}\.\d{6}Z/maps-(?:db|edge|spatial|routing|probe)$')
RETAINED=re.compile(r'^evidence/(?:P\d{2}|planning|maintenance)/[A-Za-z0-9_-]+/\d{8}T\d{6}\.\d{6}Z/(?:[A-Za-z0-9_][A-Za-z0-9_.-]*/)*[A-Za-z0-9_][A-Za-z0-9_.-]*\.(?:json|snapshot|png|zip|webm|mbtiles|pbf|tar)$|^\.tools/P03/repository-hygiene/\d{8}T\d{6}\.\d{6}Z/image\.tar$')
class Refusal(Exception):pass

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def fingerprint(p):
 s=p.lstat()
 return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_flags)
def allowed(root,path):
 try:
  rel=str(path.relative_to(root))
  return bool(ALLOW.fullmatch(rel) or RETAINED.fullmatch(rel)) and all(not p.is_symlink() for p in [path,*path.parents] if p!=root.parent) and stat.S_ISREG(path.lstat().st_mode) and path.stat().st_nlink==1 and not (path.stat().st_flags & ~0x40) and path.stat().st_uid==os.getuid()
 except (ValueError,OSError):return False

def libc():
 lib=ctypes.CDLL('/usr/lib/libSystem.B.dylib',use_errno=True)
 for name in ['clonefile','renamex_np']:
  f=getattr(lib,name);f.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint32];f.restype=ctypes.c_int
 lib.acl_get_file.argtypes=[ctypes.c_char_p,ctypes.c_int];lib.acl_get_file.restype=ctypes.c_void_p
 lib.acl_to_text.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ssize_t)];lib.acl_to_text.restype=ctypes.c_void_p
 lib.acl_free.argtypes=[ctypes.c_void_p];lib.acl_free.restype=ctypes.c_int
 lib.listxattr.argtypes=[ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int];lib.listxattr.restype=ctypes.c_ssize_t
 lib.getxattr.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_uint32,ctypes.c_int];lib.getxattr.restype=ctypes.c_ssize_t
 return lib

def acl(p):
 lib=libc();value=lib.acl_get_file(os.fsencode(p),0x100)
 if not value:
  if ctypes.get_errno()==errno.ENOENT and p.is_file() and not p.is_symlink():return b'' # Existing object with no extended ACL.
  raise Refusal('acl_unavailable')
 text=None
 try:
  size=ctypes.c_ssize_t();text=lib.acl_to_text(value,ctypes.byref(size))
  if not text:raise Refusal('acl_unavailable')
  return ctypes.string_at(text,size.value)
 finally:
  if text:lib.acl_free(text)
  lib.acl_free(value)
def xattrs(p):
 lib=libc();name=os.fsencode(p);size=lib.listxattr(name,None,0,1)
 if size<0 or size>1_048_576:raise Refusal('xattrs_unavailable')
 if not size:return {}
 buf=ctypes.create_string_buffer(size)
 if lib.listxattr(name,buf,size,1)!=size:raise Refusal('xattrs_changed')
 result={}
 for key in buf.raw.split(b'\0'):
  if not key:continue
  length=lib.getxattr(name,key,None,0,0,1)
  if length<0 or length>1_048_576:raise Refusal('xattrs_unavailable')
  value=ctypes.create_string_buffer(length)
  if lib.getxattr(name,key,value,length,0,1)!=length:raise Refusal('xattrs_changed')
  result[key]=value.raw
 return result
def metadata(p):
 s=p.stat()
 return (stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_flags,acl(p),xattrs(p))
def clone(source,target):
 if libc().clonefile(os.fsencode(source),os.fsencode(target),8|4):raise Refusal('apfs_clone_failed')
def swap(a,b):
 if libc().renamex_np(os.fsencode(a),os.fsencode(b),2):raise Refusal('atomic_swap_failed')

def reclaim_one(root,source,target,expected,clone_fn=clone):
 """Keep original bytes under a temporary path until the replacement is verified."""
 if source==target or not allowed(root,source) or not allowed(root,target):raise Refusal('path_refused')
 if source.stat().st_dev!=target.stat().st_dev:raise Refusal('different_filesystems')
 source_before,target_before=fingerprint(source),fingerprint(target)
 old=target.stat();meta=metadata(target)
 if meta!=metadata(source):raise Refusal('metadata_differs')
 if sha(source)!=expected or sha(target)!=expected:raise Refusal('hash_disagreement')
 if fingerprint(source)!=source_before or fingerprint(target)!=target_before:raise Refusal('file_changed_during_hash')
 temp=target.parent/('.maps-reclaim-'+uuid.uuid4().hex)
 swapped=False;replacement_inode=None
 try:
  clone_fn(source,temp)
  os.chflags(temp,old.st_flags) # Preserve benign UF_TRACKED; all other flags were refused.
  os.utime(temp,ns=(old.st_atime_ns,old.st_mtime_ns))
  if sha(temp)!=expected or metadata(temp)!=meta or temp.stat().st_ino==source.stat().st_ino:raise Refusal('replacement_verification_failed')
  if fingerprint(source)!=source_before or fingerprint(target)!=target_before:raise Refusal('file_changed_before_commit')
  replacement_inode=temp.stat().st_ino
  swap(temp,target);swapped=True
  if sha(target)!=expected or metadata(target)!=meta or target.stat().st_mtime_ns!=old.st_mtime_ns:raise Refusal('post_swap_verification_failed')
  if temp.stat().st_ino!=target_before[1] or sha(temp)!=expected:raise Refusal('original_changed_before_unlink')
  temp.unlink() # Only the verified redundant original storage is removed.
  return old.st_size
 except Exception:
  if swapped:
   if target.exists() and target.stat().st_ino==replacement_inode and temp.exists() and temp.stat().st_ino==target_before[1]:
    swap(temp,target);swapped=False
   else:raise Refusal('rollback_requires_manual_review') from None
  raise
 finally:
  if not swapped and temp.exists():temp.unlink()

def strings(v):
 if isinstance(v,str):yield v
 elif isinstance(v,dict):
  for x in v.values():yield from strings(x)
 elif isinstance(v,list):
  for x in v:yield from strings(x)
def busy(root):
 """Parse the full executable in args; macOS comm columns may be truncated."""
 own={os.getpid(),os.getppid()};found=[]
 for line in subprocess.check_output(['ps','-ww','-axo','pid=,args='],text=True).splitlines():
  pid,_,args=line.strip().partition(' ')
  if int(pid) in own:continue
  argv=shlex.split(args);exe=argv[0].rsplit('/',1)[-1].lower()
  if cleanup.non_build_process(root,argv,int(pid)):continue
  if not (exe.startswith('python') or exe in ['go','node','npm']):continue
  if exe=='go' and re.search(r'\b(?:build|test|run|install)\b',args):found.append(int(pid));continue
  if str(root) in args:found.append(int(pid));continue
  p=subprocess.run(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True,capture_output=True,timeout=10)
  cwd=[x[1:] for x in p.stdout.splitlines() if x.startswith('n')]
  if p.returncode and not cwd:
   try:os.kill(int(pid),0)
   except ProcessLookupError:continue
   raise Refusal('process_visibility_incomplete')
  if any(x==str(root) or x.startswith(str(root)+'/') for x in cwd):found.append(int(pid))
 return found

def active_paths(paths):
 active=set()
 # Direct open/text references supplement idle-runner and mount checks.
 for start in range(0,len(paths),150):
  result=subprocess.run(['lsof','-nP','-Fn','--',*[str(p) for p in paths[start:start+150]]],text=True,capture_output=True,timeout=45)
  if result.returncode not in [0,1] or result.stderr:raise Refusal('open_file_visibility_incomplete')
  active.update(x[1:] for x in result.stdout.splitlines() if x.startswith('n'))
 return active

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--audit',required=True,type=Path);ap.add_argument('--apply',action='store_true');ap.add_argument('--max-files',type=int,default=0);a=ap.parse_args()
 out=ROOT/'evidence/maintenance/build-reclaim-runs'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 d=dict(status='running',apply=a.apply,run_id=out.name,operation='build_storage_reclaim',source_audit=str(a.audit),source_audit_sha256=sha(a.audit),inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},free_bytes_before=shutil.disk_usage(ROOT).free,files_reclaimed=0,duplicate_logical_bytes_removed=0,skipped=[],errors=[],commands=[],preservation='Exact contents, paths, mode/owner/group/ACL/xattrs and mtime preserved. Separate inodes and copy-on-write keep future writes isolated; no hard links. No evidence/data/uploads/pinned tools or active resources removed.')
 def write():
  d['free_bytes_after']=shutil.disk_usage(ROOT).free;d['observed_free_bytes_increase']=d['free_bytes_after']-d['free_bytes_before'];d['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 def event(stage,status,**fields):
  v=dict(operation=d['operation'],run_id=out.name,stage=stage,status=status,elapsed_seconds=time.monotonic()-started,**fields)
  with (out/'progress.jsonl').open('a') as f:f.write(json.dumps(v)+'\n')
  if status in ['completed','failed'] or d['files_reclaimed']%50==0:print(json.dumps(v),flush=True)
 started=time.monotonic();lock=None;write()
 try:
  lock=(ROOT/'.tools/maintenance-cleanup.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if a.apply and busy(ROOT):raise Refusal('active_workspace_runner')
  cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());protected=[ROOT/x for x in strings(cp['active_resources']) if x.startswith('.tools/')]
  ids=subprocess.check_output(['docker','ps','-aq'],text=True).split()
  if ids:
   result=subprocess.check_output(['docker','inspect','--format','{{json .Mounts}}',*ids],text=True)
   protected += [Path(m['Source']) for row in result.splitlines() for m in json.loads(row) if m.get('Type')=='bind']
  audit=json.loads(a.audit.read_text());planned=[]
  for group in audit['groups']:
   eligible=[]
   for name in group['paths']:
    p=ROOT/name
    if not allowed(ROOT,p) or p.stat().st_size!=group['bytes'] or time.time()-p.stat().st_mtime<3600 or any(p==q or q in p.parents for q in protected):continue
    eligible.append(p)
   if len(eligible)>1:planned.append((group['sha256'],eligible))
  paths=[p for _,ps in planned for p in ps];active=active_paths(paths);d['protected_open_files']=len(active)
  planned=[(h,[p for p in ps if str(p) not in active]) for h,ps in planned];d['eligible_duplicate_logical_bytes']=sum(ps[0].stat().st_size*(len(ps)-1) for _,ps in planned if len(ps)>1);write()
  for expected,ps in planned:
   if len(ps)<2:continue
   source=ps[0]
   if a.apply and busy(ROOT):raise Refusal('active_workspace_runner')
   for target in ps[1:]:
    if a.max_files and d['files_reclaimed']>=a.max_files:break
    if not a.apply:continue
    at=time.monotonic()
    try:
     size=reclaim_one(ROOT,source,target,expected);d['files_reclaimed']+=1;d['duplicate_logical_bytes_removed']+=size
     with (out/'files.jsonl').open('a') as f:f.write(json.dumps(dict(path=str(target.relative_to(ROOT)),source=str(source.relative_to(ROOT)),sha256=expected,bytes=size,stage='committed_and_original_duplicate_unlinked',elapsed_seconds=time.monotonic()-at))+'\n')
     if d['files_reclaimed']%50==0:event('reclaim','progress',files=d['files_reclaimed']);write()
    except Refusal as e:
     d['skipped'].append(dict(path=str(target.relative_to(ROOT)),cause=str(e)));event('candidate','refused',cause=str(e))
   if a.max_files and d['files_reclaimed']>=a.max_files:break
  d['status']='passed';event('reclaim','completed',files=d['files_reclaimed']);write()
 except Exception as e:
  cause=str(e) if isinstance(e,Refusal) else type(e).__name__;d['errors'].append(cause);d['status']='failed';event('reclaim','failed',cause=cause);write()
 finally:
  if lock:lock.close()
 print(json.dumps({k:d[k] for k in ['status','files_reclaimed','duplicate_logical_bytes_removed','free_bytes_before','free_bytes_after','observed_free_bytes_increase','errors']}|dict(evidence=str(out/'report.json')),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())
