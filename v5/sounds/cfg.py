"""Paths for the sound-match pass, from the environment (defaults are the cloud work folders).
  GTS_BASE   folder of the timings to improve (ang<N>.v5.json), e.g. the live dataset
  GTS_FEAT   the timer's feature cache (ang<N>.feat.npz, from v5/full/timing.py FEAT_DIR)
  GTS_LP     saved model output (ang<N>.lp.npz)
  GTS_AUDIO  recordings (ang<N>.mp3)
  GTS_MFCC   sound-match cache, made once per recording (ang<N>.mfcc.npz, about 1 MB each)
  GTS_PH     sound-match cuts per Ang (ang<N>.json)"""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(REPO, 'lib'), REPO]
W = '/home/claude/gts_work'
BASE = os.environ.get('GTS_BASE', f'{W}/live')
FEAT = os.environ.get('GTS_FEAT', f'{W}/audio_features_cache')
LPD = os.environ.get('GTS_LP', f'{W}/lp')
AUDIO = os.environ.get('GTS_AUDIO', f'{W}/audio')
MFCC = os.environ.get('GTS_MFCC', '/home/claude/ph/mfcc')
PHD = os.environ.get('GTS_PH', '/home/claude/ph/out')
MODEL = os.path.join(HERE, 'model.pkl')
def audio(a):
    p = f'{AUDIO}/ang{a}.mp3'
    return p if os.path.exists(p) else f'/home/claude/work/audio/ang{a}.mp3'
def feat(a):
    import v5align as V
    z = np.load(f'{FEAT}/ang{a}.feat.npz'); F = V.Features.__new__(V.Features)
    for k in z.files:
        if k != '_len': setattr(F, k, z[k] if z[k].ndim else z[k].item())
    return F
