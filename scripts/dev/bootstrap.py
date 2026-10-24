#!/usr/bin/env python3
"""Idempotently initialise local Git without staging, overwriting or resetting."""
from pathlib import Path
import argparse,hashlib,json,subprocess
SOURCES={'Self-Hosted Maps Server Prompt.md':'ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b','maps-deep-research-report.md':'d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82'}
def bootstrap(root):
 root=Path(root).resolve()
 for name,expected in SOURCES.items():
  p=root/name
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('Source specification missing/changed: '+name)
 if not (root/'.gitignore').is_file():raise ValueError('Repository ignore rules required before Git initialisation')
 if (root/'.git').is_symlink():raise ValueError('Symlink Git directory not supported')
 created=not (root/'.git').exists()
 if created:subprocess.run(['git','-C',str(root),'init','--quiet','--initial-branch=main'],check=True,capture_output=True)
 inside=subprocess.run(['git','-C',str(root),'rev-parse','--show-toplevel'],check=True,text=True,capture_output=True).stdout.strip()
 if Path(inside).resolve()!=root:raise ValueError('Git root differs from requested workspace')
 staged=subprocess.run(['git','-C',str(root),'diff','--cached','--name-only'],check=True,text=True,capture_output=True).stdout.splitlines()
 return {'repository_created':created,'root':str(root),'existing_staging_preserved':True,'staged_file_count':len(staged),'source_documents_preserved':True,'mutations':['git init'] if created else [],'note':'No add, commit, checkout, clean, reset, data deletion or container/volume action.'}
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',default=str(Path(__file__).resolve().parents[2]));args=parser.parse_args();print(json.dumps(bootstrap(args.root),indent=2))
if __name__=='__main__':main()
