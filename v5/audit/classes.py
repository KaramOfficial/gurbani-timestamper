import json,os,collections,sys
O='/home/claude/gts_work/audit/r5'
R=[];G=[]
for f in os.listdir(O):
    for r in json.load(open(f'{O}/{f}')):
        (G if r.get('kind')=='gap-singing' else R).append(r)
T=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
fl=[r for r in R if r['gain']>=T and abs(r['best']-r['cut'])>=.08 and r['snd']>=3]
print('boundaries',len(R),'flagged',len(fl),f'({100*len(fl)/len(R):.1f}%)','gap-singing',len(G))
V=set('a aa i e u o'.split())
def grp(x): return 'vowel' if x in V else ('stop' if x in 'TD' else x)
c=collections.Counter((grp(r['eA']),grp(r['sB']),r['join'],'later' if r['best']>r['cut'] else 'earlier') for r in fl)
for k,v in c.most_common(30): print(v,k)
print('gap singing by length:',collections.Counter(round(g['sung'],1) for g in G).most_common(8))
json.dump(fl,open('/home/claude/gts_work/audit/r5_flagged.json','w'),ensure_ascii=False); json.dump(G,open('/home/claude/gts_work/audit/r5_gaps.json','w'),ensure_ascii=False)
