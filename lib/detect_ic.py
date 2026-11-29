#!/usr/bin/env python3
"""Detection-first word timing with Cracker's IndicConformer pa CTC model.

Replicates cracker-offline's validated front-end exactly (mel.js):
STFT n_fft=512 win=400 hop=160, magnitude, HTK mel 80 (Slaney area norm),
log(x + 2^-24), per-bin mean/std normalization over the segment.
Speech is split into utterances at pauses >= 400 ms (energy VAD); each
utterance is decoded once (greedy CTC); words are split at tokens that
start with '▁'; a word's start is the first frame of its first token span.

Usage: detect_ic.py --audio anand_sahib.mp3 --out words.json [--max-s 200]
Output: [{"w": word, "start": s, "end": s}, ...] (step0_ic_words format)
"""
import argparse
import os
import json
import re

import librosa
import numpy as np
import onnxruntime as ort

MODEL = os.environ.get("GTS_MODEL") or ("/home/hatch/workspace/cracker-offline/model/indicconformer-pa-ctc-fp32.onnx" if os.path.exists("/home/hatch/workspace/cracker-offline/model/indicconformer-pa-ctc-fp32.onnx") else "model/indicconformer-pa-ctc-fp32.onnx")
TOKENS_JS = os.environ.get("GTS_TOKENS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "tokens.js")
SR, N_FFT, HOP, WIN, N_MELS = 16000, 512, 160, 400, 80


def make_session(model=MODEL):
    """ONNX session for the IndicConformer, shared by stage 3 (detect)
    and stage 5 (famap). CUDA when onnxruntime offers it AND it actually
    initializes, CPU otherwise — same model file, same weights, only the
    execution provider changes. GTS_ORT_PROVIDERS (comma-separated list)
    overrides the choice, e.g. GTS_ORT_PROVIDERS=CPUExecutionProvider
    forces CPU for bit-exact A/B runs against older CPU-produced finals.
    """
    want = os.environ.get("GTS_ORT_PROVIDERS")
    if want:
        providers = [p.strip() for p in want.split(",") if p.strip()]
        sess = ort.InferenceSession(model, providers=providers)
        print(f"IndicConformer providers (GTS_ORT_PROVIDERS): {sess.get_providers()}")
        return sess
    avail = ort.get_available_providers()
    providers = [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider")
                 if p in avail]
    if "CUDAExecutionProvider" in providers:
        try:
            sess = ort.InferenceSession(model, providers=providers)
            print(f"IndicConformer providers: {sess.get_providers()}")
            return sess
        except Exception as e:
            print(f"CUDA session failed ({e}); falling back to CPU")
    sess = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    print(f"IndicConformer providers: {sess.get_providers()}")
    return sess


def load_tokens():
    src = open(TOKENS_JS, encoding="utf-8").read()
    arr = src[src.index("["):src.rindex("]") + 1]
    toks = json.loads(arr)
    assert toks[-1] == "<blank>" and len(toks) == 257, len(toks)
    return toks


def featurize(samples):
    """mel.js compute(), 1:1. samples: float32 mono 16k. Returns [80, T]."""
    n_frames = max(0, (len(samples) - WIN) // HOP + 1)
    hann = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(WIN) / WIN)
    fb = librosa.filters.mel(sr=SR, n_fft=N_FFT, n_mels=N_MELS, htk=True,
                             norm="slaney", fmin=0, fmax=8000)  # [80, 257]
    idx = np.arange(n_frames)[:, None] * HOP + np.arange(WIN)[None, :]
    frames = samples[idx] * hann  # [T, 400]
    spec = np.abs(np.fft.rfft(frames, n=N_FFT, axis=1))  # [T, 257]
    mel = spec @ fb.T  # [T, 80]
    out = np.log(mel + 2 ** -24).T  # [80, T]
    mean = out.mean(axis=1, keepdims=True)
    std = out.std(axis=1, keepdims=True) + 1e-5
    return ((out - mean) / std).astype(np.float32)


def vad_segments(wav, min_pause=0.40, pad=0.15):
    """Energy VAD: returns [(start_s, end_s)] of speech segments."""
    fr = int(0.01 * SR)
    n = len(wav) // fr
    rms = np.sqrt((wav[:n * fr].reshape(n, fr) ** 2).mean(axis=1) + 1e-12)
    thr = max(rms.max() * 0.08, 1e-4)
    speech = rms > thr
    segs, i = [], 0
    min_gap = int(min_pause / 0.01)
    while i < n:
        if speech[i]:
            j = i
            gap = 0
            k = i
            while k < n and gap <= min_gap:
                if speech[k]:
                    j = k
                    gap = 0
                else:
                    gap += 1
                k += 1
            segs.append((max(0.0, i * 0.01 - pad), min(len(wav) / SR, (j + 1) * 0.01 + pad)))
            i = k
        else:
            i += 1
    return segs


def decode(sess, toks, wav, s0, s1):
    seg = wav[int(s0 * SR):int(s1 * SR)]
    feats = featurize(seg)
    T = feats.shape[1]
    logp = sess.run(None, {"audio_signal": feats[None, :, :],
                           "length": np.array([T], dtype=np.int64)})[0][0]
    shift = (T * HOP / SR) / logp.shape[0]  # seconds per output frame
    ids = logp.argmax(axis=1)
    # token spans (collapse repeats, drop blank)
    spans = []
    i = 0
    blank = len(toks) - 1
    while i < len(ids):
        t = int(ids[i])
        j = i
        while j < len(ids) and int(ids[j]) == t:
            j += 1
        if t != blank:
            spans.append((t, i, j))
        i = j
    words = []
    tokens = [{"tok": toks[t], "start": s0 + a * shift, "end": s0 + b * shift}
              for t, a, b in spans]
    cur = None
    for t, a, b in spans:
        tok = toks[t]
        if tok.startswith("▁"):
            if cur:
                words.append(cur)
            cur = {"w": tok[1:], "start": s0 + a * shift, "end": s0 + b * shift}
        elif cur is not None:
            cur["w"] += tok
            cur["end"] = s0 + b * shift
        else:
            cur = {"w": tok, "start": s0 + a * shift, "end": s0 + b * shift}
    if cur:
        words.append(cur)
    return words, tokens, shift


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-s", type=float, default=None)
    args = ap.parse_args()
    toks = load_tokens()
    wav, _ = librosa.load(args.audio, sr=SR, mono=True)
    if args.max_s:
        wav = wav[:int(args.max_s * SR)]
    sess = make_session()
    segs = vad_segments(wav)
    print(f"{len(wav) / SR:.0f}s audio, {len(segs)} utterances")
    words, tokens, shift = [], [], None
    for s0, s1 in segs:
        if s1 - s0 < 0.25:
            continue
        ws, ts, shift = decode(sess, toks, wav, s0, s1)
        words.extend(ws)
        tokens.extend(ts)
    print(f"frame shift: {shift * 1000:.1f} ms · detected {len(words)} words · {len(tokens)} tokens")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False)
    tok_out = args.out.replace(".json", ".tokens.json")
    with open(tok_out, "w", encoding="utf-8") as f:
        json.dump(tokens, f, ensure_ascii=False)
    print(f"wrote {args.out} + {tok_out}")


if __name__ == "__main__":
    main()
