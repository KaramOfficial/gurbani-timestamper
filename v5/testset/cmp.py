import json,glob,os,sys
fin={(e['ang'],e['line']):[w for w in e['new']] for e in json.load(open('/home/claude/testset/original.json'))}
X,Y=sys.argv[1],sys.argv[2]
for p in sorted(glob.glob(f'out/{X}/*.json')):
    q=p.replace(f'/{X}/',f'/{Y}/')
    if not os.path.exists(q): continue
    A=json.load(open(p))['rep']['lines']; B=json.load(open(q))['rep']['lines']
    a=int(os.path.basename(p)[3:-5])
    for x,y in zip(A,B):
        if not x or not y: continue
        F=fin.get((a,x['line']))
        for i,(u,v) in enumerate(zip(x['words'],y['words'])):
            ds,de=u['start']-v['start'],u['end']-v['end']
            if abs(ds)>0.03 or abs(de)>0.03:
                f=F[i] if F and len(F)==len(x['words']) else None
                print(a,x['line'],u['word'],f"{Y}:{v['start']}-{v['end']}",f"{X}:{u['start']}-{u['end']}", f"fin:{f[1]}-{f[2]}" if f else '')
