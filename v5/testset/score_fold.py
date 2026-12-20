import json,sys,os
sys.path.insert(0,'/home/claude/work/scripts'); from trim import level, trim_word
fin={(e['ang'],e['line']):e for e in json.load(open('/home/claude/testset/original.json'))}
angs=sorted({a for a,l in fin}); A=set(angs[0::2]); B=set(angs[1::2])
def score(suf):
    res={'A':0,'B':0,'nA':0,'nB':0}
    for (a,l),e in fin.items():
        p=f'/home/claude/work/out/{suf}/ang{a}.json'
        if not os.path.exists(p): continue
        r=next((r for r in json.load(open(p))['rep']['lines'] if r and r['line']==l),None)
        if not r: continue
        lv=level(f'/home/claude/work/audio/{r.get("audio","ang%d"%a)}.mp3')
        f_=[w for w in e['new']]
        for w,f in zip(r['words'],f_):
            te=trim_word(lv,w['start'],w['end'],20,0.05,lead=False)[1]
            g=int(abs(w['start']-f[1])<=.05)+int(abs(te-f[2])<=.05)
            k='A' if a in A else 'B'; res[k]+=g; res['n'+k]+=2
    return res
if __name__=='__main__':
    for s in sys.argv[1:]: print(s,score(s))
