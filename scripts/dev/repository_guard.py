#!/usr/bin/env python3
"""Check Git candidates without staging or printing possible secret contents."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
import multiprocessing
import hashlib,json,re,stat,subprocess
ROOT=Path(__file__).resolve().parents[2]
SIGNATURES=[('private_key',re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----')),('aws_access_id',re.compile(rb'\bAKIA[A-Z0-9]{16}\b')),('github_classic_token',re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{36,255}\b')),
 # The exact shapes of scripts/security/history_secrets.py, which looks through the whole history.
 ('github_fine_token',re.compile(rb'\bgithub_pat_[A-Za-z0-9_]{60,}\b')),('slack_token',re.compile(rb'\bxox[abposr]-[A-Za-z0-9-]{10,}\b')),('google_api_key',re.compile(rb'\bAIza[0-9A-Za-z_-]{35}\b')),
 ('signed_token',re.compile(rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{20,}\b'))]
# Every match contains one of these literal prefixes. C-level byte searches
# avoid running word-boundary regular expressions across ordinary binary
# evidence; matching files still receive the unchanged complete expression.
PREFIXES={'private_key':(b'-----BEGIN ',),'aws_access_id':(b'AKIA',),'github_classic_token':tuple(b'gh'+bytes([kind])+b'_' for kind in b'pousr'),
 'github_fine_token':(b'github_pat_',),'slack_token':(b'xox',),'google_api_key':(b'AIza',),'signed_token':(b'eyJ',)}
def scan_paths(root,paths):
 errors=[]
 for relative in paths:
  path=(root/relative)
  try:info=path.lstat()
  except FileNotFoundError:continue
  if not stat.S_ISREG(info.st_mode):continue
  if info.st_size>10_000_000:errors.append({'path':str(relative),'code':'LARGE_SOURCE_ARTIFACT'});continue
  if path.name=='.env' or path.name.startswith('.env.') or path.suffix.lower() in {'.pbf','.mbtiles','.pmtiles','.sqlite','.sqlite3','.gpkg','.tif','.tiff','.key','.pem'} or str(relative).startswith(('data/originals/','data/inbox/','data/derived/','data/runtime/','config/local/','.tools/')) or '/HumanResponsibility/resources/' in str(relative) and path.name!='.gitkeep':errors.append({'path':str(relative),'code':'PRIVATE_OR_RAW_INPUT_CANDIDATE'});continue
  body=path.read_bytes()
  for code,pattern in SIGNATURES:
   if any(prefix in body for prefix in PREFIXES[code]) and pattern.search(body):errors.append({'path':str(relative),'code':code})
 return errors
def scan_candidates(root,paths):
 # Bound both pending tasks and memory: four chunks of 64 paths at a time.
 # Each worker reads at most one <=10 MB file. Independent POSIX workers
 # avoid the interpreter lock while processing this large small-file inventory.
 # The standalone command starts single-threaded; fork is available on the
 # supported macOS/Linux hosts. Other platforms retain bounded threads.
 # Joining in input order retains
 # the serial scanner's complete findings and order, including duplicate paths.
 if len(paths)<=256:return scan_paths(root,paths)
 errors=[]
 executor=ProcessPoolExecutor if 'fork' in multiprocessing.get_all_start_methods() else ThreadPoolExecutor
 options={'mp_context':multiprocessing.get_context('fork')} if executor is ProcessPoolExecutor else {}
 with executor(max_workers=4,**options) as pool:
  for first in range(0,len(paths),256):
   end=min(first+256,len(paths))
   pending=[pool.submit(scan_paths,root,paths[i:min(i+64,end)]) for i in range(first,end,64)]
   for future in pending:errors.extend(future.result())
 return errors
def main():
 p=subprocess.run(['git','ls-files','--cached','--others','--exclude-standard'],cwd=ROOT,text=True,capture_output=True,check=True);paths=p.stdout.splitlines();errors=scan_candidates(ROOT,paths);print(json.dumps({'passed':not errors,'checked_git_candidates':len(paths),'findings':errors,'scope':'Source/secret signature guard; possible content never emitted; not a complete credential or supply-chain audit'},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())
