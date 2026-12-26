import json,os,sys,numpy as np,librosa,hashlib
sys.path[:0]=['/home/claude/ph','/home/claude/gurbani-timestamper/lib']
from markers import is_marker
TS='/home/claude/gurbani-timestamper/v5/testset'
def audio(a):
    for d in ['/home/claude/gts_work/audio','/home/claude/work/audio','/home/claude/work/audio_all']:
        p=f'{d}/ang{a}.mp3'
        if os.path.exists(p): return p
def lines():
    """(ang,line) -> dict(words=[(w,s,e)], whole=bool, cuts=set((k,'s'|'e')) or None)"""
    L={}
    for e in json.load(open(f'{TS}/testset.json'))['original']:
        L[(e['ang'],e['line'])]=dict(words=[tuple(w) for w in e['final']],cuts=None,src='final')
    for t in json.load(open(f'{TS}/ticks.json')).values():
        ws=[tuple(w) for w in t['words'] if not is_marker(w[0])]
        k=(t['ang'],t['line'])
        if 'cuts' in t:
            if k not in L: L[k]=dict(words=ws,cuts={(i,e) for i,e in t['cuts']},src='part')
            elif L[k]['cuts'] is not None: L[k]['cuts']|={(i,e) for i,e in t['cuts']}
        elif k not in L or L[k]['cuts'] is not None: L[k]=dict(words=ws,cuts=None,src='tick')
    G=json.load(open('/home/claude/aud/guess.json')); T=json.load(open('/home/claude/aud/gticks.json'))
    E={f"{e['ang']}:{e['line']}":e for e in json.load(open('/tmp/moves_ents.json'))}
    for key,g in G.items():
        a,l=map(int,key.split(':')); ws=[tuple(w) for w in g]
        if f'a{a}-l{l}-final' in T: L[(a,l)]=dict(words=ws,cuts=None,src='guess-final')
        elif f'a{a}-l{l}-issue' in T:
            r=E[key]['v']['r3b']; c=set()
            for k,(x,y) in enumerate(zip(r,ws)):
                if abs(x[1]-y[1])>.05: c.add((k,'s'))
                if abs(x[2]-y[2])>.05: c.add((k,'e'))
            if (a,l) in L and L[(a,l)]['cuts'] is None: continue
            L[(a,l)]=dict(words=ws,cuts=c,src='guess-issue')
    # test version check page (Dec 22 18:55): 1046:27 and 12:2 final; issue cuts approved on 954:36 and 1430:37 (1272:25 cut not approved)
    G2=json.load(open('/home/claude/aud/guess2.json'))
    for key,mode in [('1046:27','final'),('12:2','final'),('954:36','issue'),('1430:37','issue')]:
        a,l=map(int,key.split(':')); g=G2[key]; ws=[tuple(w) for w in g['guess']]
        if mode=='final': L[(a,l)]=dict(words=ws,cuts=None,src='check-final')
        else:
            c=set()
            for k,(x,y) in enumerate(zip(g['now'],g['guess'])):
                if abs(x[1]-y[1])>.05: c.add((k,'s'))
                if abs(x[2]-y[2])>.05: c.add((k,'e'))
            if (a,l) in L and L[(a,l)]['cuts'] is None: continue
            if (a,l) in L: L[(a,l)]['cuts']|=c; L[(a,l)]['words']=ws
            else: L[(a,l)]=dict(words=ws,cuts=c,src='check-issue')
    # round 4 check page (Dec 22): 283:25, 917:7, 1272:25 final; risky-lines page: 44:20 final
    for key,ws in json.load(open('/home/claude/aud/guess3.json')).items():
        a,l=map(int,key.split(':')); L[(a,l)]=dict(words=[tuple(w) for w in ws],cuts=None,src='check2-final')
    return {k:v for k,v in L.items() if audio(k[0])}
def held(k): return int(hashlib.md5(f'{k[0]}:{k[1]}'.encode()).hexdigest(),16)%3==0
def feats(a,t0,t1):
    y,sr=librosa.load(audio(a),sr=16000,offset=max(0,t0),duration=t1-max(0,t0))
    m=librosa.feature.mfcc(y=y,sr=sr,n_mfcc=13,n_fft=400,hop_length=160,n_mels=40)
    e=librosa.feature.rms(y=y,frame_length=400,hop_length=160); le=np.log(e+1e-5)
    m[0]=le[0,:m.shape[1]]
    X=np.vstack([m,librosa.feature.delta(m),librosa.feature.delta(m,order=2)]).T
    X=(X-X.mean(0))/(X.std(0)+1e-6)
    return X,max(0,t0)
if __name__=='__main__':
    L=lines(); import collections
    print(len(L), collections.Counter(v['src'] for v in L.values()), sum(held(k) for k in L))
