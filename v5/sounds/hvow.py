import json,sys,numpy as np,collections
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/v5/sounds','/home/claude/gurbani-timestamper/lib']
import cfg; from data import lines; from phon import sounds
A=lines(); VOW={'a','aa','i','u','e','ai','o','au'}
def vowel_before(w):
    s=sounds(w)
    if not s: return '?'
    last,opt=s[-1]
    if last in VOW: return 'mukta' if (opt and last=='a') else last
    return 'cons'
rows=[]
for (a,l),v in sorted(A.items()):
    ws=v['words']
    for k in range(1,len(ws)):
        if not ws[k][0].startswith('ਹ'): continue
        if v['cuts'] is not None and (k,'s') not in v['cuts']: continue
        s=ws[k][1]; pe=ws[k-1][2]
        try: F=cfg.feat(a)
        except Exception: continue
        sil=sum(F.sil[int(round(min(pe,s)*100))-2:int(round(s*100))+3])
        rows.append(dict(a=a,l=l,w0=ws[k-1][0],w1=ws[k][0],s=s,pe=pe,vb=vowel_before(ws[k-1][0]),sil=int(sil),gap=round(s-pe,2)))
json.dump(rows,open('/home/claude/aud/hrows.json','w'),ensure_ascii=False)
after=[r for r in rows if r['sil']==0 and r['gap']<=.1]
print('approved ਹ starts',len(rows),'after a vowel, no silence',len(after))
print(collections.Counter(r['vb'] for r in after))
for r in after: print(r['a'],r['l'],r['w0'],r['w1'],r['vb'],r['s'],r['gap'])
