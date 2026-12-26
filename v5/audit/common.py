"""Shared pieces of the boundary audit (26 Dec, Karam: "a foolproof method of auditing").
Evidence is a frame classifier of this voice's sounds (log-mel + level lanes, 10 ms), trained on the
middle of word starts and ends across the live data; it never looks at how a cut was placed."""
import os,sys,json,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.abspath(os.path.join(HERE,'../..'))
sys.path[:0]=[f'{R}/lib',f'{R}/v5/sounds',R]
import cfg
from phon import sounds
from markers import is_marker
FEAT=os.environ.get('GTS_FEAT','/home/claude/gts_work/feat_all'); cfg.FEAT=FEAT
AUDIO=os.environ.get('GTS_AUDIO','/home/claude/work/audio_all')
BROAD={'a':'a','aa':'aa','i':'i','e':'e','ai':'e','u':'u','o':'o','au':'o','T':'T','Th':'T','D':'D','Dh':'D',
       's':'s','z':'s','h':'h','n':'n','r':'r','l':'l','v':'v','y':'y'}
CLASSES=['gap','a','aa','i','e','u','o','T','D','s','h','n','r','l','v','y']
CI={c:i for i,c in enumerate(CLASSES)}
def first_sound(w):
    x=sounds(w); return BROAD.get(x[0][0]) if x else None
def last_sound(w):
    x=[c for c,o in sounds(w) if not o]; return BROAD.get(x[-1]) if x else None
def mel(path):
    import librosa
    y,sr=librosa.load(path,sr=16000,mono=True)
    M=librosa.feature.melspectrogram(y=y,sr=sr,n_fft=640,win_length=640,hop_length=160,center=False,n_mels=40,fmin=60,fmax=7800,power=2.0)
    L=np.log(M+1e-8).T.astype(np.float32); L-=L.mean(0); return L
def frames(L,F):
    """Per-frame vectors: mel at offsets -4,-2,0,2,4 frames, plus voiced, hiss, level."""
    n=min(len(L),len(F.v)); L=L[:n]
    P=np.pad(L,((4,4),(0,0)),mode='edge')
    X=np.concatenate([P[4+o:4+o+n] for o in (-4,-2,0,2,4)],1)
    lvl=np.clip(np.asarray(F.lvl[:n],dtype=np.float32),0,1.5)[:,None]
    return np.concatenate([X,np.asarray(F.voiced[:n],np.float32)[:,None],np.asarray(F.hiss[:n],np.float32)[:,None],lvl],1)
def ang_words(D):
    """(line, [words without markers]) for an Ang file."""
    return [(li+1,[w for w in L['words'] if not is_marker(w['word'])]) for li,L in enumerate(D['lines'])]
