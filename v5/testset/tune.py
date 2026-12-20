import json,subprocess,sys,os
sys.path.insert(0,'/home/claude/work/scripts'); from score_fold import score
O="77:2,3,6,9,10,11 96:24,28,31 92:10 242:1 144:27,36 377:25 368:2 296:30 530:3 273:48 99:12 594:11 208:18 947:30 951:8".split()
G=[O[i::4] for i in range(4)]
def run(name,wj):
    if os.path.exists(f'/home/claude/work/out/{name}/done'): return score(name)
    ps=[subprocess.Popen(['python3','scripts/run_test.py',name]+g,env=dict(os.environ,WJ=json.dumps(wj)),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd='/home/claude/work') for g in G]
    [p.wait() for p in ps]; open(f'/home/claude/work/out/{name}/done','w').write(json.dumps(wj))
    return score(name)
base={'dur':6.0,'cut':4.0,'v4':1.0,'lead':1.0,'gap_voiced':0.8,'sig_short':0.40}
cur=dict(base); best=run('t_base',{}); print('base',best,flush=True)
for p in ['dur','cut','v4','lead','gap_voiced','sig_short']:
    for m in (0.5,2.0):
        wj=dict(cur); wj[p]=round(cur[p]*m,3)
        name='t_'+'_'.join(f'{k}{v}' for k,v in sorted(wj.items()) if v!=base[k]) or 't_base'
        r=run(name,wj); print(p,wj[p],r,flush=True)
        if r['A']>best['A']: best=r; cur=wj; print('  -> take',cur,flush=True)
print('FINAL',cur,best,flush=True)
json.dump({'weights':cur,'score':best},open('/home/claude/work/tuned.json','w'))
