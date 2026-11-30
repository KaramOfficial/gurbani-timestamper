#!/usr/bin/env python3
"""Stage 5 — forced-alignment char map, per LINE (fixes detect_fa.py's fragility:
no VAD-utterance word assignment — every word belongs to exactly one
line span by construction, spans widened +/-0.6 s).
Per line: featurize span -> IndicConformer posteriors -> CTC Viterbi
with the line's full written token sequence as a hard in-order prior ->
every token's entry frame = the char map; word start = first token entry.
Writes output/<stem>.famap.json + coverage/score report.
Usage: .venv/bin/python fa_map.py <job-stem>  (a bare number N still
means ang<N>, as before)
"""
import json, os, sys, unicodedata
import numpy as np
import librosa
import onnxruntime as ort
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from detect_ic import load_tokens, featurize, make_session, MODEL, SR
from rules.sggs import spoken_form, STRIP, ORDINAL  # granth grammar: rules/sggs.py

_arg = sys.argv[1]
STEM = f"ang{_arg}" if _arg.isdigit() else _arg
toks = load_tokens()
tok_id = {t: i for i, t in enumerate(toks)}
BLANK = len(toks) - 1

def tokenize_word(w, prev=None, prev2=None, nxt=None):
    raw = unicodedata.normalize('NFC', w)
    # ੴ is sung as two words, ਇਕ ਓਅੰਕਾਰ (same expansion as ctc_align):
    # align the written symbol against the tokens of its spoken form.
    if raw == 'ੴ':
        return tokenize_word('ਇਕ') + tokenize_word('ਓਅੰਕਾਰ')
    # A BARE digit word (no dandas) is SPOKEN in the recitation — e.g. the
    # ੫ of ਗਉੜੀ ਮਹਲਾ ੫ is sung ਪੰਜਵਾ. Expand it to its spoken form so the
    # forced alignment has a token path. Digit MARKERS wrapped in ॥ ॥
    # (verse numbers) are unspoken: they keep the old path (digits stripped
    # -> no tokens -> no FA start -> interpolated span, as in ctc_align).
    bare = ''.join(ch for ch in raw if ch not in '।॥;,.·—-() ')
    if '॥' not in raw and '।' not in raw and bare in ORDINAL:
        form = spoken_form(bare, prev, prev2, nxt)
        if form is None:
            return []  # unsung set-number: no token path, like a marker
        w = form
    else:
        w = ''.join(ch for ch in raw if ch not in STRIP)
    ids, pos, first = [], 0, True
    while pos < len(w):
        best, bestlen = None, 0
        for L in range(min(6, len(w) - pos), 0, -1):
            piece = w[pos:pos + L]
            cand = ('▁' + piece) if first else piece
            if cand in tok_id and L > bestlen:
                best, bestlen = tok_id[cand], L
        if best is None and first:
            ids.append(tok_id['▁']); first = False; continue
        if best is None:
            pos += 1; continue
        ids.append(best); pos += bestlen; first = False
    return ids

def viterbi(logp, seq):
    T = logp.shape[0]
    S = np.empty(2 * len(seq) + 1, dtype=np.int64)
    S[0::2] = BLANK
    S[1::2] = seq
    Ls = len(S)
    emit = logp[:, S]
    neg = -1e30
    prev = np.full(Ls, neg); prev[0] = emit[0, 0]
    if Ls > 1: prev[1] = emit[0, 1]
    back = np.zeros((T, Ls), dtype=np.int16)
    for t in range(1, T):
        c0 = prev
        c1 = np.full(Ls, neg); c1[1:] = prev[:-1]
        c2 = np.full(Ls, neg); c2[2:] = prev[:-2]
        ok = (S != BLANK) & (S != np.concatenate(([BLANK, BLANK], S[:-2])))
        c2 = np.where(ok, c2, neg)
        stack = np.stack([c0, c1, c2])
        back[t] = stack.argmax(axis=0).astype(np.int16)
        prev = stack.max(axis=0) + emit[t]
    end_state = Ls - 1 if prev[Ls - 1] >= prev[Ls - 2] else Ls - 2
    score = prev[end_state] / T
    path = np.zeros(T, dtype=np.int64)
    s = end_state
    for t in range(T - 1, -1, -1):
        path[t] = s
        s = s - back[t, s]
    return path, float(score)

ref = json.load(open(f'app_data/{STEM}.json'))
wav, _ = librosa.load(f'audio/{STEM}.mp3', sr=SR, mono=True)
sess = make_session()
dur = len(wav) / SR

out_lines, n_ok, n_words = [], 0, 0
for li, line in enumerate(ref['lines']):
    s0 = max(0.0, line['start'] - 0.6)
    s1 = min(dur, line['end'] + 0.6)
    seq, wbounds = [], []
    for wi, w in enumerate(line['words']):
        ids = tokenize_word(w['word'],
                            line['words'][wi - 1]['word'] if wi else None,
                            line['words'][wi - 2]['word'] if wi > 1 else None,
                            line['words'][wi + 1]['word'] if wi + 1 < len(line['words']) else None)
        wbounds.append((wi, len(seq), len(ids)))
        seq.extend(ids)
    seg = wav[int(s0 * SR):int(s1 * SR)]
    feats = featurize(seg)
    logp = sess.run(None, {"audio_signal": feats[None, :, :],
                           "length": np.array([feats.shape[1]], dtype=np.int64)})[0][0]
    shift = (feats.shape[1] * 160 / SR) / logp.shape[0]
    path, score = viterbi(logp, np.array(seq, dtype=np.int64))
    entry = {}
    for p, tidx in enumerate(seq):
        frames = np.nonzero(path == 2 * p + 1)[0]
        entry[p] = s0 + (frames[0] if len(frames) else 0) * shift
    words_out = []
    for wi, p0, cnt in wbounds:
        words_out.append({'word': line['words'][wi]['word'],
                          'fa_start': round(entry[p0], 3) if cnt else None})
        n_words += 1
    if score > -2.5: n_ok += 1
    out_lines.append({'line': li + 1, 'score': round(score, 3), 'words': words_out,
                      'tokens': [{'tok': toks[t], 'start': round(entry[p], 3)}
                                 for p, t in enumerate(seq)]})
low = [(l['line'], l['score']) for l in out_lines if l['score'] <= -2.5]
print(f"lines {len(out_lines)} · words {n_words} · lines with good path score {n_ok} · low-score lines {low}")
json.dump({'ang': STEM, 'lines': out_lines}, open(f'output/{STEM}.famap.json', 'w'), ensure_ascii=False, indent=1)
print(f"wrote output/{STEM}.famap.json")
