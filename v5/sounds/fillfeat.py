"""Make the sound features (GTS_FEAT/ang<N>.feat.npz) for Angs that have none, from GTS_AUDIO/ang<N>.mp3.
usage: fillfeat.py ANG...   (each recording is decoded once; Angs that already have features are skipped)"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.abspath(os.path.join(HERE,'../..'))
sys.path[:0]=[f'{R}/lib',f'{R}/v5/full',R,HERE]
import cfg
FD=cfg.FEAT; os.makedirs(FD,exist_ok=True); os.environ['FEAT_DIR']=FD
import timing
for a in map(int,sys.argv[1:]):
    if os.path.exists(f'{FD}/ang{a}.feat.npz'): continue
    p=cfg.audio(a)
    if not os.path.exists(p): print('no audio for Ang',a,flush=True); continue
    timing.features(os.path.dirname(p),a); print('features',a,flush=True)
