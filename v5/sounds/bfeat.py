"""Sound features for a long recording (a Bani's joined track) in pieces of about 7 minutes, so it fits in
memory; each piece gets its own level scale, as each Ang recording does. Pieces overlap by 10 s and are
joined at the middle of the overlap.   usage: bfeat.py MP3 OUT.feat.npz"""
import sys,os,numpy as np
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..')); sys.path[:0]=[f'{R}/lib',R]
import v5align as V
mp3,out=sys.argv[1],sys.argv[2]
wav=V.load_audio(mp3); sr=V.SR; H=int(V.HOP*sr)
N=(len(wav)-int(.04*sr))//H; PIECE,OV=42000,1000   # frames: 420 s pieces, 10 s overlap
lanes={}
for c in range(0,N,PIECE):
    a=max(0,c-OV); b=min(len(wav),(c+PIECE+OV)*H+int(.04*sr))
    F=V.Features(np.ascontiguousarray(wav[a*H:b])); off=c-a; take=min(PIECE,N-c)
    for k,v in vars(F).items():
        if k=='wav' or not isinstance(v,np.ndarray) or v.ndim==0 or abs(len(v)-F.n)>3: continue
        lanes.setdefault(k,[]).append(v[off:off+take])
    del F
z={k:np.concatenate(v) for k,v in lanes.items()}
first=V.Features(np.ascontiguousarray(wav[:min(len(wav),60*sr)]))
for k,v in vars(first).items():
    if k not in z and k!='wav': z[k]=np.asarray(v)
z['n']=np.asarray(N)
np.savez_compressed(out,_len=len(wav),**z); print(os.path.basename(mp3),N/100,'s',flush=True)
