import sys,json,pickle,numpy as np
sys.path.insert(0,'/home/claude/gurbani-timestamper/v5/audit')
from common import *
M=pickle.load(open('/home/claude/gts_work/audit_clf.pkl','rb')); clf,mu,sd=M['clf'],M['mu'],M['sd']; IDX=list(clf.classes_)
SH={'gap':'_','a':'a','aa':'A','i':'i','e':'e','u':'u','o':'o','T':'t','D':'d','s':'s','h':'h','n':'n','r':'r','l':'l','v':'v','y':'y'}
cache={}
def show(key,old,new,label=''):
    if key not in cache:
        F=cfg.feat(key); V=(frames(mel(f'{AUDIO}/ang{key}.mp3'),F)-mu)/sd; P=clf.predict_proba(V); cache[key]=(F,P)
    F,P=cache[key]; lo=int(round(min(old,new)*100))-15; hi=int(round(max(old,new)*100))+12
    cls=''.join(SH[CLASSES[IDX[int(np.argmax(P[j]))]]] for j in range(lo,hi))
    lane=''.join('S' if F.sil[j] else ('V' if F.voiced[j] else ('h' if F.hiss[j] else ('b' if F.breath[j] else '.'))) for j in range(lo,hi))
    def mark(s):
        o=int(round(old*100))-lo; n=int(round(new*100))-lo; L=list(s)
        for p,c in sorted([(o,'|'),(n,'^')],reverse=True): L.insert(p,c)
        return ''.join(L)
    print(label, f'{old}->{new}'); print('  sound ',mark(lane)); print('  heard ',mark(cls))
