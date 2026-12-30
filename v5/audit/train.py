"""Train the sound classifier on weak labels from the live timings (most cuts are right: 825 of 881 approved).
usage: train.py LIVE_DIR OUT.pkl ANG..."""
import sys,json,pickle,random,numpy as np
from common import *
LIVE,OUT=sys.argv[1],sys.argv[2]; angs=[int(a) if a.isdigit() else a for a in sys.argv[3:]]
X=[];Y=[]
for a in angs:
    F=cfg.feat(a); L=mel(f'{AUDIO}/ang{a}.mp3'); V=frames(L,F); n=len(V)
    D=json.load(open(f'{LIVE}/ang{a}.v6fast.json'))
    def add(t0,t1,c):
        for j in range(int(round(t0*100)),int(round(t1*100))):
            if 0<=j<n: X.append(V[j]); Y.append(CI[c])
    for li,W in ang_words(D):
        for k,w in enumerate(W):
            fs,ls=first_sound(w['word']),last_sound(w['word'])
            if w['end']-w['start']<.25: continue
            if fs: add(w['start']+(0 if fs in 'TD' else .02),w['start']+(.04 if fs in 'TD' else .07),fs)
            if ls and ls not in 'TD': add(w['end']-.07,w['end']-.02,ls)
            if k+1<len(W) and W[k+1]['start']-w['end']>=.2:
                for j in range(int(round(w['end']*100))+3,int(round(W[k+1]['start']*100))-3):
                    if 0<=j<n and (F.sil[j] or F.breath[j]) and not F.voiced[j]: X.append(V[j]); Y.append(CI['gap'])
    print(a,len(Y),flush=True)
X=np.array(X,np.float32); Y=np.array(Y)
mu,sd=X.mean(0),X.std(0)+1e-6
from sklearn.neural_network import MLPClassifier
idx=np.random.RandomState(0).permutation(len(Y)); X=(X-mu)/sd
clf=MLPClassifier(hidden_layer_sizes=(256,),max_iter=40,early_stopping=True,random_state=0,batch_size=512)
clf.fit(X[idx],Y[idx]); print('val acc',clf.best_validation_score_, 'classes',{CLASSES[c]:int((Y==c).sum()) for c in range(len(CLASSES))})
pickle.dump({'clf':clf,'mu':mu,'sd':sd},open(OUT,'wb'))
