import sys, json, pickle
sys.path.insert(0,'/home/claude/gurbani-timestamper/lib'); sys.path.insert(0,'/home/claude/gurbani-timestamper')
import numpy as np, v5align as V
a=int(sys.argv[1]); t0=float(sys.argv[2]); t1=float(sys.argv[3])
F=pickle.load(open(f'/home/claude/work/cache/ang{a}.feat.pkl','rb'))
for i in range(F.i(t0),F.i(t1),2):
    print(f"{i*V.HOP:.2f} q{int(F.quiet[i])} hiss{int(F.hiss[i]) if hasattr(F,'hiss') else '-'} v{F.v[i]:.1f} voi{int(F.voiced[i]) if hasattr(F,'voiced') else '-'}")
