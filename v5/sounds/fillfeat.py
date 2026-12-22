import sys,os,numpy as np
sys.path[:0]=['/home/claude/gurbani-timestamper/lib','/home/claude/gurbani-timestamper/v5/full','/home/claude/gurbani-timestamper','/home/claude/ph']
os.environ['FEAT_DIR']='/home/claude/gts_work/audio_features_cache'
from data import audio
import timing
for a in map(int,sys.argv[1:]):
    if os.path.exists(f'/home/claude/gts_work/audio_features_cache/ang{a}.feat.npz'): continue
    timing.features(os.path.dirname(audio(a)),a); print(a,flush=True)
