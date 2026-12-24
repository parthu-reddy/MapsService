import json,sys,glob,re
for f in glob.glob(sys.argv[1]+'/**/playwright.json',recursive=True):
    d=json.load(open(f))
    def w(s):
        for x in s.get('suites',[]): w(x)
        for sp in s.get('specs',[]):
            for t in sp['tests']:
                for r in t['results']:
                    if r['status']=='skipped': continue
                    m=re.sub(r'\x1b\[[0-9;]*m','','; '.join(e.get('message','')[:int(sys.argv[2]) if len(sys.argv)>2 else 330] for e in r.get('errors',[])))
                    print(r['status'],t['projectName'],sp['file'].split('/')[-1]+':'+str(sp['line']),sp['title'][:75],r['duration'],[e['location']['line'] for e in r.get('errors',[]) if e.get('location')],m.replace('\n',' ') if m else '')
    w(d)
