import json,sys,os,re,glob
W=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,W); sys.path.insert(0,'/home/user/gurbani-timestamper/lib')
from verdicts import load_marks, check
V4='/home/user/karamofficial/gurbani-checker/data/backup/v4-files'
AF='/tmp/claude-0/s/362291859408/scratchpad/claude-0/a/00000000-0000-0000-0000-000000000000/scratchpad/artifact-files'
pages={}
for h in glob.glob(AF+'/*/index.html'):
    s=open(h).read(); m=re.search(r'<script id="data" type="application/json">(.*?)</script>',s,re.S)
    if not m: continue
    for e in json.loads(m.group(1)):
        if 'v' in e and 'new' in e['v'] and isinstance(e['ang'],int):
            pages[(e['ang'],e['line'])]=[(w[0],w[1],w[2]) for w in e['v']['new']]
TR='/root/.claude/projects/-home-user-gurbani-timestamper/13c6a2ac-459c-5b66-b5b7-344d392e07bd/tool-results/'
C=load_marks([TR+'mcp-claude-artifacts-blob-1797719464074-81gxqm.txt',TR+'mcp-claude-artifacts-blob-1797719464931-1ob78l.txt'],pages)
def run(suffix, quiet=False):
    rows=[]
    for c in C:
        d0=json.load(open(f'{V4}/ang{c["ang"]}.v4.json'))
        p=f'{W}/out/ang{c["ang"]}.{suffix}.json'
        d1=json.load(open(p)) if os.path.exists(p) else None
        o0,s0=check(c,d0); o1,s1=check(c,d1) if d1 else (None,None)
        rows.append((c,o0,s0,o1,s1))
    if not quiet:
        for c,o0,s0,o1,s1 in rows:
            mk='  ' if o0==o1 else ('++' if o1 else '--')
            print(mk,c['ang'],c['line'],c['word'],c['kind'],'heard',c['heard'],'| v4',s0,o0,'| new',s1,o1)
    n=len(rows); a=sum(1 for r in rows if r[1]); b=sum(1 for r in rows if r[3])
    fx=sum(1 for r in rows if not r[1] and r[3]); br=sum(1 for r in rows if r[1] and not r[3])
    print(f'{n} checked words: V4 {a}/{n}, {suffix} {b}/{n}; fixed {fx}, made worse {br}')
    return rows
if __name__=='__main__': run(sys.argv[1] if len(sys.argv)>1 else 'refined')
